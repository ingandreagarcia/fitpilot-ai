import { Component, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { PlanStateService } from '../../core/plan-state.service';

@Component({
  selector: 'app-plan-view',
  standalone: true,
  imports: [CommonModule],
  template: `
    @if (state.currentPlan(); as plan) {
      <section class="plan-container">
        <div class="top-bar">
          <div>
            <h2>Tu plan de entrenamiento ({{ plan.duracion_semanas }} {{ plan.duracion_semanas === 1 ? 'semana' : 'semanas' }})</h2>
            <p class="muted">Visualización activa durante la sesión actual.</p>
          </div>
          <button type="button" class="btn-secondary" (click)="goBack()">Crear nuevo plan</button>
        </div>

        <div class="insights-grid">
          <div class="card">
            <h3>Estimación experimental de adherencia</h3>
            @if (plan.estimacion_adherencia.estado === 'disponible' && plan.estimacion_adherencia.indicador_numerico !== null) {
              <div class="score-row">
                <span class="score-value">{{ plan.estimacion_adherencia.indicador_numerico }}</span>
                <span class="score-cat">{{ plan.estimacion_adherencia.categoria_orientativa }}</span>
              </div>
            } @else {
              <p class="unavailable-msg">
                {{ plan.estimacion_adherencia.mensaje_estado || 'Estimación experimental no disponible temporalmente.' }}
              </p>
            }
            <p class="notice">{{ plan.estimacion_adherencia.aviso_transparencia }}</p>
          </div>

          <div class="card">
            <h3>Recomendaciones de organización y constancia</h3>
            <ul class="recs-list">
              @for (rec of plan.recomendaciones.items; track rec.titulo) {
                <li>
                  <strong>{{ rec.titulo }}</strong>
                  <p>{{ rec.detalle }}</p>
                </li>
              }
            </ul>
          </div>
        </div>

        <div class="weeks-tabs" role="tablist" aria-label="Semanas del plan">
          @for (semana of plan.semanas; track semana.numero_semana) {
            <button
              type="button"
              role="tab"
              class="week-tab"
              [class.active]="activeWeek()?.numero_semana === semana.numero_semana"
              [attr.aria-selected]="activeWeek()?.numero_semana === semana.numero_semana"
              (click)="selectWeek(semana.numero_semana)"
            >
              Semana {{ semana.numero_semana }}
            </button>
          }
        </div>

        @if (activeWeek(); as semana) {
          <div class="week-block" role="tabpanel">
            <div class="sessions-grid">
              @for (sesion of semana.sesiones; track sesion.session_id) {
                <article class="session-card">
                  <header class="session-header">
                    <strong>Día {{ sesion.dia_semana_sugerido }}</strong>
                    <span>{{ sesion.duracion_estimada_min }} min aprox.</span>
                  </header>
                  @for (ex of sesion.ejercicios; track ex.ejercicio_id) {
                    <div class="exercise-item">
                      <img [src]="ex.imagen_url" [alt]="ex.nombre" class="exercise-img" loading="lazy" />
                      <div class="exercise-info">
                        <h4>{{ ex.nombre }}</h4>
                        <p class="meta">{{ ex.series }} series · {{ ex.repeticiones_o_duracion }} · Descanso {{ ex.descanso_segundos }}s</p>
                        <p class="desc">{{ ex.instrucciones_basicas }}</p>
                        <a [href]="ex.video_url" target="_blank" rel="noopener noreferrer" class="video-link">
                          Ver video demostrativo en YouTube ↗
                        </a>
                      </div>
                    </div>
                  }
                </article>
              }
            </div>
          </div>
        }
      </section>
    } @else {
      <section class="card empty-state">
        <h2>No hay un plan activo en esta sesión</h2>
        <p>Completa tu perfil o carga el perfil de demostración para generar un plan.</p>
        <button type="button" class="btn-primary" (click)="goBack()">Ir al formulario</button>
      </section>
    }
  `,
  styles: [
    `
      .plan-container {
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
      }
      .top-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
      }
      .muted {
        color: #94a3b8;
        margin: 0.2rem 0 0;
      }
      .insights-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 1rem;
      }
      .card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.25rem;
      }
      .score-row {
        display: flex;
        align-items: baseline;
        gap: 0.75rem;
        margin: 0.75rem 0;
      }
      .score-value {
        font-size: 2.25rem;
        font-weight: 800;
        color: #34d399;
      }
      .score-cat {
        background: rgba(16, 185, 129, 0.15);
        color: #34d399;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        font-weight: 600;
      }
      .unavailable-msg {
        color: #fbbf24;
        font-weight: 600;
      }
      .notice {
        font-size: 0.8rem;
        color: #94a3b8;
        border-top: 1px solid #334155;
        padding-top: 0.65rem;
      }
      .recs-list {
        padding-left: 1.1rem;
        margin: 0.5rem 0 0;
      }
      .recs-list li {
        margin-bottom: 0.65rem;
      }
      .recs-list p {
        margin: 0.2rem 0 0;
        color: #cbd5e1;
        font-size: 0.9rem;
      }
      .weeks-tabs {
        display: flex;
        gap: 0.5rem;
        overflow-x: auto;
        padding-bottom: 0.25rem;
        border-bottom: 1px solid #334155;
      }
      .week-tab {
        background: #1e293b;
        color: #cbd5e1;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 0.55rem 1.05rem;
        font-weight: 600;
        cursor: pointer;
        white-space: nowrap;
      }
      .week-tab.active {
        background: #10b981;
        color: #022c22;
        border-color: #10b981;
      }
      .sessions-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
        gap: 1rem;
      }
      .session-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1rem;
        display: flex;
        flex-direction: column;
        gap: 0.85rem;
      }
      .session-header {
        display: flex;
        justify-content: space-between;
        border-bottom: 1px solid #334155;
        padding-bottom: 0.5rem;
      }
      .exercise-item {
        display: flex;
        gap: 0.75rem;
        align-items: flex-start;
      }
      .exercise-img {
        width: 96px;
        height: 64px;
        object-fit: contain;
        border-radius: 8px;
        background: #0f172a;
        flex-shrink: 0;
      }
      .exercise-info h4 {
        margin: 0;
        font-size: 0.98rem;
      }
      .meta {
        margin: 0.2rem 0;
        font-size: 0.82rem;
        color: #34d399;
      }
      .desc {
        margin: 0.2rem 0 0.35rem;
        font-size: 0.85rem;
        color: #cbd5e1;
      }
      .video-link {
        font-size: 0.84rem;
        color: #38bdf8;
        text-decoration: none;
        font-weight: 600;
      }
      .btn-primary,
      .btn-secondary {
        border: none;
        border-radius: 8px;
        padding: 0.6rem 1rem;
        cursor: pointer;
        font-weight: 600;
      }
      .btn-primary {
        background: #10b981;
        color: #022c22;
      }
      .btn-secondary {
        background: #334155;
        color: #f8fafc;
      }
    `,
  ],
})
export class PlanViewComponent {
  readonly state = inject(PlanStateService);
  private readonly router = inject(Router);
  readonly selectedWeek = signal<number>(1);

  readonly activeWeek = computed(() => {
    const plan = this.state.currentPlan();
    if (!plan || plan.semanas.length === 0) return null;
    return plan.semanas.find((s) => s.numero_semana === this.selectedWeek()) ?? plan.semanas[0];
  });

  selectWeek(numeroSemana: number): void {
    this.selectedWeek.set(numeroSemana);
  }

  goBack(): void {
    this.selectedWeek.set(1);
    this.router.navigate(['/']);
  }
}
