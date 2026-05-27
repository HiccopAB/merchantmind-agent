import { DataWarmup } from "@/components/DataWarmup";
import { Header } from "@/components/Header";
import { Sidebar } from "@/components/Sidebar";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-background">
      <DataWarmup />
      <Sidebar />
      <div className="lg:pl-72">
        <Header />
        <main className="px-5 py-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
