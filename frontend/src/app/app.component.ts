import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  template: `
    <div class="app-shell">
      <header class="app-header">
        <div class="brand">
          <span class="logo-dot"></span>
          <h1>FitPilot AI</h1>
          <span class="badge">Copiloto de Adherencia · MVP</span>
        </div>
        <p class="clinical-banner">
          Herramienta de organización y constancia. No realiza diagnósticos médicos ni sustituye la orientación profesional.
        </p>
      </header>
      <main class="app-main">
        <router-outlet />
      </main>
    </div>
  `,
  styles: [
    `
      .app-shell {
        min-height: 100vh;
        background: #0f172a;
        color: #f8fafc;
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
      }
      .app-header {
        background: #1e293b;
        border-bottom: 1px solid #334155;
        padding: 1rem 1.5rem;
      }
      .brand {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        flex-wrap: wrap;
      }
      .logo-dot {
        width: 12px;
        height: 12px;
        border-radius: 50%;
        background: #10b981;
      }
      .brand h1 {
        margin: 0;
        font-size: 1.35rem;
      }
      .badge {
        background: rgba(16, 185, 129, 0.15);
        color: #34d399;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
      }
      .clinical-banner {
        margin: 0.5rem 0 0;
        font-size: 0.85rem;
        color: #94a3b8;
      }
      .app-main {
        max-width: 1080px;
        margin: 0 auto;
        padding: 1.5rem;
      }
    `,
  ],
})
export class AppComponent {}
