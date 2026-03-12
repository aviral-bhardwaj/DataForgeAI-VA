"use client";
import { useCallback, useRef } from "react";
import { useAppStore, StreamEvent } from "@/lib/store";

export function useSSE() {
  const eventSourceRef = useRef<EventSource | null>(null);
  const {
    setIsGenerating,
    setGenerationStep,
    addGenerationEvent,
    appendStreamContent,
    resetGeneration,
  } = useAppStore();

  const startStream = useCallback(
    (url: string, options?: { method?: string; body?: string }) => {
      resetGeneration();
      setIsGenerating(true);

      // For POST requests, we use fetch with streaming
      if (options?.method === "POST") {
        fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: options.body,
        }).then(async (response) => {
          const reader = response.body?.getReader();
          if (!reader) return;

          const decoder = new TextDecoder();
          let buffer = "";

          while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop() || "";

            for (const line of lines) {
              if (line.startsWith("data: ")) {
                try {
                  const event: StreamEvent = JSON.parse(line.slice(6));
                  handleEvent(event);
                } catch {
                  // skip malformed JSON
                }
              }
            }
          }
          setIsGenerating(false);
        }).catch(() => {
          setIsGenerating(false);
        });
        return;
      }

      // For GET requests, use EventSource
      const es = new EventSource(url);
      eventSourceRef.current = es;

      es.onmessage = (e) => {
        try {
          const event: StreamEvent = JSON.parse(e.data);
          handleEvent(event);
        } catch {
          // skip
        }
      };

      es.onerror = () => {
        es.close();
        setIsGenerating(false);
      };
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    []
  );

  const handleEvent = useCallback(
    (event: StreamEvent) => {
      addGenerationEvent(event);

      switch (event.event) {
        case "step_start":
          setGenerationStep(event.step || "");
          break;
        case "token":
          if (event.step && event.content) {
            appendStreamContent(event.step, event.content);
          }
          break;
        case "generation_complete":
          setIsGenerating(false);
          break;
        case "error":
          setIsGenerating(false);
          break;
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    []
  );

  const stopStream = useCallback(() => {
    eventSourceRef.current?.close();
    setIsGenerating(false);
  }, [setIsGenerating]);

  return { startStream, stopStream };
}
