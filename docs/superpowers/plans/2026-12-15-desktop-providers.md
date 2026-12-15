# Nina desktop provider milestone

Keep the existing QML application, persistent conversations and SPS boundaries. This milestone
makes a usable desktop chat slice; research automation and skill activation remain separate.

1. Preserve local and cloud configurations independently in settings. Require an explicit switch
   before sending to the active cloud route; invalidate it when the destination changes. Never
   send on configuration changes, store raw keys in settings, or automatically fall back online.
2. Use a cancelable Qt network transport with fixed loopback Ollama and independently tested vendor
   codecs. Keep keys out of URLs and errors. Display route state and actionable errors.
3. Add local model discovery and explicit downloads alongside a connection check. Offer actual
   offline speech when dependencies are installed, and honest text-only degradation.
4. Show a polished Home workspace and accessible settings. Verify offscreen desktop startup and
   end-to-end local chat using a loopback service double; distinguish this from live provider tests.
