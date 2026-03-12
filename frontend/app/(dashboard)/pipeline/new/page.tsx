"use client";
import { Suspense } from "react";
import { PipelineBuilder } from "@/components/pipeline/PipelineBuilder";
import { Header } from "@/components/layout/Header";

export default function NewPipelinePage() {
  return (
    <>
      <Header title="New Pipeline" />
      <Suspense fallback={<div className="p-6 text-muted-foreground">Loading...</div>}>
        <PipelineBuilder />
      </Suspense>
    </>
  );
}
