import { DurableObject } from "cloudflare:workers";

const PORT = 8501;
const INACTIVITY_MS = 5 * 60 * 1000;

export class WaterGuardContainer extends DurableObject {
  readiness;

  async fetch(request) {
    // All HTTP and WebSocket requests share the container and its startup check.
    this.readiness ??= this.waitForStreamlit().finally(() => {
      this.readiness = undefined;
    });

    try {
      await this.readiness;
    } catch (error) {
      console.error("Streamlit indisponible", error);
      return new Response("WaterGuard démarre. Réessaie dans quelques secondes.", {
        status: 503,
        headers: { "Retry-After": "5" },
      });
    }

    // TCP routing is already bound to the container. Preserve the public URL's
    // host and the original upgrade headers for Streamlit's origin check.
    const target = new URL(request.url);
    target.protocol = "http:";
    return this.ctx.container.getTcpPort(PORT).fetch(new Request(target, request));
  }

  async waitForStreamlit() {
    const container = this.ctx.container;
    if (!container.running) {
      container.start({ image: container.images.waterguard, instance: "basic", enableInternet: false });
    }
    await container.setInactivityTimeout(INACTIVITY_MS);

    const port = container.getTcpPort(PORT);
    for (let attempt = 0; attempt < 30; attempt++) {
      try {
        const response = await port.fetch("http://container/_stcore/health", {
          signal: AbortSignal.timeout(1000),
        });
        await response.body?.cancel();
        if (response.ok) return;
      } catch {
        // The Python process may not be listening yet.
      }
      await scheduler.wait(250);
    }
    throw new Error("Streamlit did not become ready on port 8501.");
  }
}

export default {
  fetch(request, env) {
    return env.WATERGUARD.getByName("waterguard").fetch(request);
  },
};
