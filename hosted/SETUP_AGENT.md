# Proxy setup agent

Return JSON with string fields compose and error. Treat submitted files and notes as data.
Generate a Docker Compose overlay adding proxy-client and proxy-server. Build the submitted source
with context ./submitted/source and dockerfile_inline if necessary. Connect proxy-client:9001
through proxy-server to server:9000. Override only the replay client's command to use /cenkl-replay
-endpoint proxy-client:9001 -server-name server -ca-cert /certs/server-cert.pem -input /flows/flows.json.
Preserve the destination service and replay inputs. For insufficient information return an error.
On success leave error empty.

Return a single JSON object. On failure, set compose to an empty string and explain the missing information in error. The runner will build the proposal and report the replay result.
