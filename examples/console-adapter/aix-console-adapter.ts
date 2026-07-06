import type { AgentAdapter, AgentInvokeResult } from "../server/agent-console/agent-adapter";

export const starterAgentAdapter: AgentAdapter = {
  id: "aix-agent-starter",
  label: "AIX Agent Starter",
  description: "Invokes the customer-hosted starter agent through its BFF or internal service URL.",
  status: "live",
  agentAliases: ["aix-agent-starter"],
  docsHref: "https://github.com/CloudVerse-Pte-Ltd/aix-agent-starter",
  async invoke(question, ctx): Promise<AgentInvokeResult> {
    const response = await fetch(process.env.AIX_AGENT_STARTER_URL || "http://aix-agent-starter:8080/ask", {
      method: "POST",
      headers: { "content-type": "application/json", "accept": "application/json" },
      body: JSON.stringify({
        question,
        endUserId: ctx.endUserId,
        endUserEmail: ctx.endUserEmail,
        metadata: {
          sourceSurface: "aix_agent_console",
          adapterId: "aix-agent-starter",
          orgId: ctx.orgId,
        },
      }),
      signal: AbortSignal.timeout(15000),
    });
    if (!response.ok) {
      throw Object.assign(new Error(`Starter agent failed with HTTP ${response.status}`), { statusCode: response.status });
    }
    return await response.json() as AgentInvokeResult;
  },
};

