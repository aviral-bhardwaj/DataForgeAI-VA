"use client";

export function Header({ title }: { title: string }) {
  return (
    <header className="border-b border-border px-6 py-4">
      <h1 className="text-xl font-semibold">{title}</h1>
    </header>
  );
}
