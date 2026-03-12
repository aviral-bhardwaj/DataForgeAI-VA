"use client";
import Link from "next/link";
import {
  Database,
  Code2,
  BarChart3,
  Shield,
  Workflow,
  FileText,
  ArrowRight,
  Sparkles,
} from "lucide-react";

const features = [
  {
    icon: Code2,
    title: "PySpark Notebooks",
    description:
      "Production-ready Databricks notebooks with proper imports, widgets, and Delta Lake patterns.",
  },
  {
    icon: Database,
    title: "Unity Catalog Schemas",
    description:
      "DDL statements and YAML metadata with 3-part naming, TBLPROPERTIES, and partitioning.",
  },
  {
    icon: BarChart3,
    title: "Dashboard Configs",
    description:
      "Recharts-compatible JSON and Databricks SQL dashboard configurations with sample data.",
  },
  {
    icon: Shield,
    title: "Data Quality Rules",
    description:
      "Great Expectations validation suites with null checks, range validation, and uniqueness.",
  },
  {
    icon: Workflow,
    title: "Pipeline DAG",
    description:
      "Interactive React Flow diagrams showing data flow from sources through transforms to targets.",
  },
  {
    icon: FileText,
    title: "Documentation",
    description:
      "Comprehensive README with architecture diagrams, runbooks, and monitoring guidelines.",
  },
];

const examples = [
  {
    title: "Sales Ingestion",
    description:
      'Ingest daily CSV files from S3 into Bronze Delta table, transform to Silver with deduplication and type casting.',
  },
  {
    title: "Customer 360",
    description:
      'Build a customer 360 pipeline joining Salesforce, order history, and support tickets with SCD Type 2.',
  },
  {
    title: "Streaming Anomaly Detection",
    description:
      'Create a Structured Streaming pipeline reading from Kafka, detecting anomalies with sliding windows.',
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border/40 backdrop-blur-sm sticky top-0 z-50 bg-background/80">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles className="h-6 w-6 text-primary" />
            <span className="text-xl font-bold">DataForge AI</span>
          </div>
          <nav className="hidden md:flex items-center gap-6 text-sm text-muted-foreground">
            <a href="#features" className="hover:text-foreground transition">
              Features
            </a>
            <a href="#examples" className="hover:text-foreground transition">
              Examples
            </a>
            <Link
              href="/projects"
              className="bg-primary text-primary-foreground px-4 py-2 rounded-md hover:bg-primary/90 transition"
            >
              Start Building
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section className="py-24 px-6">
        <div className="max-w-4xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-primary/30 text-primary text-sm mb-8">
            <Sparkles className="h-3 w-3" />
            AI-Powered Data Engineering
          </div>
          <h1 className="text-5xl md:text-7xl font-bold tracking-tight mb-6">
            Describe your pipeline.
            <br />
            <span className="text-primary">Get production code.</span>
          </h1>
          <p className="text-xl text-muted-foreground mb-10 max-w-2xl mx-auto">
            Transform natural language descriptions into production-ready
            PySpark notebooks, Unity Catalog schemas, dashboards, and data
            quality rules — all optimized for Databricks.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link
              href="/projects"
              className="inline-flex items-center gap-2 bg-primary text-primary-foreground px-8 py-3 rounded-lg text-lg font-medium hover:bg-primary/90 transition"
            >
              Start Building Free
              <ArrowRight className="h-5 w-5" />
            </Link>
          </div>

          {/* Demo Preview */}
          <div className="mt-16 rounded-xl border border-border bg-card p-6 text-left max-w-3xl mx-auto">
            <div className="flex items-center gap-2 mb-4">
              <div className="w-3 h-3 rounded-full bg-red-500" />
              <div className="w-3 h-3 rounded-full bg-yellow-500" />
              <div className="w-3 h-3 rounded-full bg-green-500" />
              <span className="text-xs text-muted-foreground ml-2">
                DataForge AI Pipeline Builder
              </span>
            </div>
            <div className="font-mono text-sm space-y-2">
              <p className="text-muted-foreground">
                {">"} Describe your pipeline:
              </p>
              <p className="text-primary">
                &quot;Ingest daily sales CSVs from S3, deduplicate by order_id,
                calculate total_amount, write Bronze and Silver Delta
                tables&quot;
              </p>
              <div className="border-t border-border my-4" />
              <p className="text-green-400">
                Generating PySpark notebook... done
              </p>
              <p className="text-green-400">
                Generating Unity Catalog schema... done
              </p>
              <p className="text-green-400">
                Generating dashboard config... done
              </p>
              <p className="text-green-400">
                Generating data quality rules... done
              </p>
              <p className="text-green-400">
                Generating documentation... done
              </p>
              <p className="text-muted-foreground mt-2">
                6 artifacts generated successfully
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-24 px-6 border-t border-border/40">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-4">
            Everything you need for data pipelines
          </h2>
          <p className="text-muted-foreground text-center mb-16 max-w-2xl mx-auto">
            One prompt generates a complete, production-ready data engineering
            pipeline with all the artifacts you need.
          </p>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((feature) => (
              <div
                key={feature.title}
                className="p-6 rounded-xl border border-border bg-card hover:border-primary/50 transition"
              >
                <feature.icon className="h-8 w-8 text-primary mb-4" />
                <h3 className="text-lg font-semibold mb-2">{feature.title}</h3>
                <p className="text-sm text-muted-foreground">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Examples */}
      <section id="examples" className="py-24 px-6 border-t border-border/40">
        <div className="max-w-4xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-4">
            Try these examples
          </h2>
          <p className="text-muted-foreground text-center mb-12">
            Click any example to see what DataForge AI can generate.
          </p>
          <div className="space-y-4">
            {examples.map((ex) => (
              <Link
                key={ex.title}
                href={`/pipeline/new?example=${encodeURIComponent(ex.description)}`}
                className="block p-6 rounded-xl border border-border bg-card hover:border-primary/50 transition group"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-semibold mb-1 group-hover:text-primary transition">
                      {ex.title}
                    </h3>
                    <p className="text-sm text-muted-foreground">
                      {ex.description}
                    </p>
                  </div>
                  <ArrowRight className="h-5 w-5 text-muted-foreground group-hover:text-primary transition" />
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border/40 py-8 px-6">
        <div className="max-w-7xl mx-auto flex items-center justify-between text-sm text-muted-foreground">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            <span>DataForge AI</span>
          </div>
          <p>Built for data engineers, by AI.</p>
        </div>
      </footer>
    </div>
  );
}
