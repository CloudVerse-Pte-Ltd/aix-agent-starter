# Starter Agent Setup

To connect an agent to CloudVerse AIX, create or discover a workload, govern it with a profile, mint a workload-scoped runtime key, and route every model call through the AIX gateway.

The browser must never receive the runtime key. Keep the key in the agent service or BFF and stamp the end user as invocation metadata.

Retrieval evidence should reference the source chunk that answered the question. If no chunk was used, return no citation rather than inventing one.

