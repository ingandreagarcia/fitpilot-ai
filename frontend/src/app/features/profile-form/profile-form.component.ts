import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import {
  AbstractControl,
  FormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
  ValidatorFn,
  Validators,
} from '@angular/forms';
import { Router } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { PlanStateService } from '../../core/plan-state.service';
import {
  BarreraConstancia,
  CreatePlanRequest,
  TipoEjercicio,
} from '../../core/models';

function arrayLengthValidator(min: number, max?: number): ValidatorFn {
  return (control: AbstractControl): ValidationErrors | null => {
    const value = control.value;
    const len = Array.isArray(value) ? value.length : 0;
    if (len < min || (max !== undefined && len > max)) {
      return { arrayLength: { min, max: max ?? null, actual: len } };
    }
    return null;
  };
}

@Component({
  selector: 'app-profile-form',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  template: `
    <section class="card">
      <div class="card-header">
        <div>
          <h2>Configura tu perfil y restricciones profesionales</h2>
          <p class="subtitle">
            Sin crear cuenta ni historial previo. Respetamos al 100 % las indicaciones de tu profesional.
          </p>
        </div>
        <button type="button" class="btn-secondary" (click)="loadDemoProfile()" [disabled]="loadingDemo()">
          {{ loadingDemo() ? 'Cargando...' : 'Cargar perfil de demostración' }}
        </button>
      </div>

      @if (state.errorMessage(); as error) {
        <div class="alert-error" role="alert">{{ error }}</div>
      }

      <div class="stepper" aria-label="Pasos del formulario">
        <div class="step-pill" [class.active]="currentStep() === 1" [class.completed]="currentStep() === 2">
          <span class="step-num">1</span>
          <span>Tu perfil</span>
        </div>
        <div class="step-divider" aria-hidden="true"></div>
        <div class="step-pill" [class.active]="currentStep() === 2">
          <span class="step-num">2</span>
          <span>Indicaciones y restricciones</span>
        </div>
      </div>

      @if (state.loading()) {
        <div class="loading-overlay" role="status" aria-live="polite">
          <div class="loading-box">
            <span class="spinner" aria-hidden="true"></span>
            <div>
              <strong>Generando tu plan personalizado...</strong>
              <p class="loading-sub">
                Validando restricciones, consultando estimación experimental y preparando recomendaciones...
              </p>
            </div>
          </div>
        </div>
      }

      <form [formGroup]="form" (ngSubmit)="submit()" class="step-form">
        @if (currentStep() === 1) {
          <div class="section-block" formGroupName="perfil">
            <h3>Paso 1 · Tu perfil</h3>

            <div class="fields-grid">
              <label>
                Edad (opcional)
                <input type="number" formControlName="edad" min="14" max="100" placeholder="Ej. 32" />
              </label>

              <label>
                Nivel de experiencia
                <select formControlName="nivel_experiencia">
                  <option value="principiante">Principiante</option>
                  <option value="intermedio">Intermedio</option>
                  <option value="avanzado">Avanzado</option>
                </select>
              </label>

              <label>
                Objetivo principal
                <select formControlName="objetivo">
                  <option value="acondicionamiento_general">Acondicionamiento general</option>
                  <option value="fuerza">Fuerza</option>
                  <option value="resistencia">Resistencia</option>
                  <option value="movilidad">Movilidad</option>
                </select>
              </label>

              <label>
                Lugar de entrenamiento
                <select formControlName="lugar_entrenamiento">
                  <option value="casa">Casa</option>
                  <option value="gimnasio">Gimnasio</option>
                </select>
              </label>

              <label>
                Días disponibles por semana (1–7)
                <input type="number" formControlName="dias_disponibles_semana" min="1" max="7" />
              </label>

              <label>
                Tiempo máximo por sesión (min)
                <input type="number" formControlName="tiempo_max_sesion_min" min="15" max="180" />
              </label>

              <label>
                Motivación actual (1–10)
                <input type="number" formControlName="motivacion" min="1" max="10" />
              </label>
            </div>

            <div class="checkbox-group">
              <span>Equipamiento disponible</span>
              <div class="chips">
                @for (item of equipmentOptions; track item.value) {
                  <label class="chip">
                    <input
                      type="checkbox"
                      [checked]="isSelected('perfil', 'equipamiento_disponible', item.value)"
                      (change)="toggleArrayValue('perfil', 'equipamiento_disponible', item.value)"
                    />
                    {{ item.label }}
                  </label>
                }
              </div>
            </div>

            <div class="checkbox-group">
              <span>Barreras principales (1–4)</span>
              <div class="chips">
                @for (item of barrierOptions; track item.value) {
                  <label class="chip">
                    <input
                      type="checkbox"
                      [checked]="isSelected('perfil', 'barreras_principales', item.value)"
                      (change)="toggleArrayValue('perfil', 'barreras_principales', item.value)"
                    />
                    {{ item.label }}
                  </label>
                }
              </div>
            </div>
          </div>

          <div class="footer-actions footer-end">
            <button
              type="button"
              class="btn-primary"
              (click)="nextStep()"
              [disabled]="state.loading() || form.controls.perfil.invalid"
            >
              Siguiente
            </button>
          </div>
        } @else {
          <div class="section-block" formGroupName="restricciones_profesionales">
            <h3>Paso 2 · Indicaciones y restricciones profesionales</h3>

            <div class="fields-grid">
              <label>
                Frecuencia semanal objetivo (1–7)
                <input type="number" formControlName="frecuencia_semanal_objetivo" min="1" max="7" />
              </label>

              <label>
                Frecuencia semanal máxima (opcional, 1–7)
                <input type="number" formControlName="frecuencia_semanal_maxima" min="1" max="7" />
              </label>

              <label>
                Duración máxima por sesión (min)
                <input type="number" formControlName="duracion_max_sesion_min" min="15" max="180" />
              </label>
            </div>

            <div class="checkbox-group">
              <span>Seleccione solo los ejercicios que su entrenador ha excluido</span>
              <div class="chips">
                @for (item of exerciseTypes; track item.value) {
                  <label class="chip">
                    <input
                      type="checkbox"
                      [checked]="isSelected('restricciones_profesionales', 'tipos_ejercicio_excluidos', item.value)"
                      (change)="toggleArrayValue('restricciones_profesionales', 'tipos_ejercicio_excluidos', item.value)"
                    />
                    {{ item.label }}
                  </label>
                }
              </div>
              <p class="field-hint">
                <span class="hint-icon" aria-hidden="true">!</span>
                Si no le han restringido ningún ejercicio, no seleccione nada.
              </p>
            </div>

            <label>
              Observaciones adicionales
              <textarea formControlName="observaciones_adicionales" rows="3" maxlength="500"></textarea>
            </label>
          </div>

          <div class="footer-actions">
            <label class="weeks-select">
              Duración del plan (1–4 semanas)
              <select formControlName="duracion_semanas">
                <option [ngValue]="1">1 semana</option>
                <option [ngValue]="2">2 semanas</option>
                <option [ngValue]="3">3 semanas</option>
                <option [ngValue]="4">4 semanas</option>
              </select>
            </label>

            <div class="action-buttons">
              <button type="button" class="btn-secondary" (click)="prevStep()" [disabled]="state.loading()">
                Anterior
              </button>
              <button type="submit" class="btn-primary" [disabled]="state.loading() || form.invalid">
                {{ state.loading() ? 'Generando plan...' : 'Generar plan personalizado' }}
              </button>
            </div>
          </div>
        }
      </form>
    </section>
  `,
  styles: [
    `
      .card {
        position: relative;
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 1.5rem;
      }
      .stepper {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 1.25rem;
        padding: 0.75rem 1rem;
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 10px;
      }
      .step-pill {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 0.9rem;
        color: #94a3b8;
        font-weight: 600;
      }
      .step-pill.active {
        color: #f8fafc;
      }
      .step-pill.completed {
        color: #34d399;
      }
      .step-num {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        border-radius: 50%;
        background: #334155;
        color: #f8fafc;
        font-size: 0.8rem;
      }
      .step-pill.active .step-num {
        background: #10b981;
        color: #022c22;
      }
      .step-pill.completed .step-num {
        background: rgba(16, 185, 129, 0.2);
        color: #34d399;
        border: 1px solid #10b981;
      }
      .step-divider {
        flex: 1;
        height: 1px;
        background: #334155;
      }
      .step-form {
        display: flex;
        flex-direction: column;
        gap: 1.25rem;
      }
      .fields-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
        gap: 0.9rem;
      }
      .loading-overlay {
        position: fixed;
        inset: 0;
        background: rgba(15, 23, 42, 0.78);
        backdrop-filter: blur(3px);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 1000;
        padding: 1rem;
      }
      .loading-box {
        display: flex;
        align-items: center;
        gap: 1rem;
        max-width: 460px;
        background: #1e293b;
        border: 1px solid #10b981;
        border-radius: 14px;
        padding: 1.25rem 1.5rem;
        color: #f8fafc;
      }
      .loading-sub {
        margin: 0.25rem 0 0;
        font-size: 0.85rem;
        color: #94a3b8;
      }
      .spinner {
        width: 34px;
        height: 34px;
        border-radius: 50%;
        border: 3px solid rgba(16, 185, 129, 0.25);
        border-top-color: #10b981;
        animation: fitpilot-spin 0.8s linear infinite;
        flex-shrink: 0;
      }
      @keyframes fitpilot-spin {
        to {
          transform: rotate(360deg);
        }
      }
      .card-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 1rem;
        flex-wrap: wrap;
        margin-bottom: 1.25rem;
      }
      .subtitle {
        color: #94a3b8;
        margin: 0.25rem 0 0;
        font-size: 0.9rem;
      }
      .grid-form {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 1.5rem;
      }
      .section-block {
        display: flex;
        flex-direction: column;
        gap: 0.85rem;
      }
      label {
        display: flex;
        flex-direction: column;
        gap: 0.35rem;
        font-size: 0.9rem;
        color: #cbd5e1;
      }
      input,
      select,
      textarea {
        background: #0f172a;
        border: 1px solid #334155;
        color: #f8fafc;
        border-radius: 8px;
        padding: 0.55rem 0.75rem;
        font-size: 0.95rem;
      }
      .chips {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-top: 0.35rem;
      }
      .chip {
        flex-direction: row;
        align-items: center;
        background: #0f172a;
        border: 1px solid #334155;
        padding: 0.35rem 0.6rem;
        border-radius: 8px;
        font-size: 0.82rem;
        cursor: pointer;
      }
      .field-hint {
        display: flex;
        align-items: center;
        gap: 0.45rem;
        margin: 0.45rem 0 0;
        font-size: 0.82rem;
        color: #94a3b8;
      }
      .hint-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 18px;
        height: 18px;
        border-radius: 50%;
        background: rgba(251, 191, 36, 0.18);
        border: 1px solid #fbbf24;
        color: #fbbf24;
        font-weight: 700;
        font-size: 0.75rem;
        flex-shrink: 0;
      }
      .footer-actions {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        gap: 1rem;
        flex-wrap: wrap;
        padding-top: 1rem;
        border-top: 1px solid #334155;
      }
      .footer-end {
        justify-content: flex-end;
      }
      .action-buttons {
        display: flex;
        gap: 0.75rem;
        align-items: center;
      }
      .btn-primary {
        background: #10b981;
        color: #022c22;
        font-weight: 700;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 1.4rem;
        cursor: pointer;
      }
      .btn-secondary {
        background: #334155;
        color: #f8fafc;
        border: none;
        border-radius: 10px;
        padding: 0.6rem 1rem;
        cursor: pointer;
      }
      .alert-error {
        background: rgba(239, 68, 68, 0.15);
        border: 1px solid #ef4444;
        color: #fecaca;
        padding: 0.85rem 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
      }
    `,
  ],
})
export class ProfileFormComponent {
  private readonly fb = inject(FormBuilder);
  private readonly api = inject(ApiService);
  readonly state = inject(PlanStateService);
  private readonly router = inject(Router);

  readonly loadingDemo = signal(false);
  readonly currentStep = signal<1 | 2>(1);

  nextStep(): void {
    if (this.form.controls.perfil.invalid) {
      this.form.controls.perfil.markAllAsTouched();
      return;
    }
    this.state.setError(null);
    this.currentStep.set(2);
  }

  prevStep(): void {
    this.state.setError(null);
    this.currentStep.set(1);
  }

  readonly equipmentOptions = [
    { value: 'sin_equipo', label: 'Sin equipo' },
    { value: 'colchoneta', label: 'Colchoneta' },
    { value: 'mancuernas', label: 'Mancuernas' },
    { value: 'bandas_elasticas', label: 'Bandas elásticas' },
    { value: 'kettlebell', label: 'Kettlebell' },
    { value: 'barra', label: 'Barra' },
    { value: 'maquinas_gimnasio', label: 'Máquinas de gimnasio' },
  ];

  readonly barrierOptions: { value: BarreraConstancia; label: string }[] = [
    { value: 'falta_tiempo', label: 'Falta de tiempo' },
    { value: 'fatiga_energia', label: 'Fatiga o poca energía' },
    { value: 'falta_espacio_equipo', label: 'Falta de espacio/equipo' },
    { value: 'olvido_organizacion', label: 'Olvido / organización' },
    { value: 'desmotivacion', label: 'Desmotivación' },
  ];

  readonly exerciseTypes: { value: TipoEjercicio; label: string }[] = [
    { value: 'fuerza', label: 'Fuerza' },
    { value: 'cardio_resistencia', label: 'Cardio / Resistencia' },
    { value: 'movilidad', label: 'Movilidad' },
    { value: 'core', label: 'Core' },
    { value: 'funcional', label: 'Funcional' },
  ];

  readonly form = this.fb.group({
    duracion_semanas: [2, [Validators.required, Validators.min(1), Validators.max(4)]],
    perfil: this.fb.group({
      edad: [null as number | null, [Validators.min(14), Validators.max(100)]],
      nivel_experiencia: ['principiante', Validators.required],
      objetivo: ['acondicionamiento_general', Validators.required],
      lugar_entrenamiento: ['casa', Validators.required],
      dias_disponibles_semana: [3, [Validators.required, Validators.min(1), Validators.max(7)]],
      tiempo_max_sesion_min: [30, [Validators.required, Validators.min(15), Validators.max(180)]],
      equipamiento_disponible: [['sin_equipo'], arrayLengthValidator(1)],
      motivacion: [7, [Validators.required, Validators.min(1), Validators.max(10)]],
      barreras_principales: [
        ['falta_tiempo'] as BarreraConstancia[],
        arrayLengthValidator(1, 4),
      ],
    }),
    restricciones_profesionales: this.fb.group({
      frecuencia_semanal_objetivo: [3, [Validators.required, Validators.min(1), Validators.max(7)]],
      frecuencia_semanal_maxima: [4 as number | null, [Validators.min(1), Validators.max(7)]],
      duracion_max_sesion_min: [30, [Validators.required, Validators.min(15), Validators.max(180)]],
      tipos_ejercicio_permitidos: [[] as TipoEjercicio[]],
      tipos_ejercicio_excluidos: [[] as TipoEjercicio[]],
      observaciones_adicionales: ['', Validators.maxLength(500)],
    }),
  });

  private getArrayControl(
    group: 'perfil' | 'restricciones_profesionales',
    field: string
  ): AbstractControl | null {
    return this.form.get([group, field]) as AbstractControl | null;
  }

  isSelected(group: 'perfil' | 'restricciones_profesionales', field: string, value: string): boolean {
    const arr = (this.getArrayControl(group, field)?.value as unknown as string[] | null) ?? [];
    return arr.includes(value);
  }

  toggleArrayValue(group: 'perfil' | 'restricciones_profesionales', field: string, value: string): void {
    const ctrl = this.getArrayControl(group, field);
    if (!ctrl) return;
    const current = [...((ctrl.value as unknown as string[] | null) ?? [])];
    const idx = current.indexOf(value);
    if (idx >= 0) {
      current.splice(idx, 1);
    } else {
      current.push(value);
    }
    ctrl.setValue(current);
  }

  loadDemoProfile(): void {
    this.loadingDemo.set(true);
    this.state.setError(null);
    this.api.getDemoProfile().subscribe({
      next: (demo) => {
        this.form.patchValue(demo);
        this.loadingDemo.set(false);
      },
      error: () => {
        this.state.setError('No se pudo cargar el perfil de demostración.');
        this.loadingDemo.set(false);
      },
    });
  }

  submit(): void {
    if (this.form.invalid) return;
    this.state.setLoading(true);
    this.state.setError(null);
    const raw = this.form.getRawValue();
    const rawEdad = raw.perfil.edad as number | string | null | undefined;
    const rawFrecMax = raw.restricciones_profesionales.frecuencia_semanal_maxima as
      | number
      | string
      | null
      | undefined;
    const payload: CreatePlanRequest = {
      duracion_semanas: Number(raw.duracion_semanas),
      perfil: {
        ...(raw.perfil as CreatePlanRequest['perfil']),
        edad: rawEdad === '' || rawEdad === null || rawEdad === undefined ? null : Number(rawEdad),
      },
      restricciones_profesionales: {
        ...(raw.restricciones_profesionales as CreatePlanRequest['restricciones_profesionales']),
        tipos_ejercicio_permitidos: [],
        frecuencia_semanal_maxima:
          rawFrecMax === '' || rawFrecMax === null || rawFrecMax === undefined
            ? null
            : Number(rawFrecMax),
        observaciones_adicionales:
          raw.restricciones_profesionales.observaciones_adicionales?.trim() || null,
      },
    };
    this.api.createPlan(payload).subscribe({
      next: (plan) => {
        this.state.setPlan(plan);
        this.state.setLoading(false);
        this.router.navigate(['/plan']);
      },
      error: (err) => {
        const msg =
          err?.error?.message ??
          'No se pudo generar el plan. Verifica tus datos y las restricciones profesionales.';
        this.state.setError(msg);
        this.state.setLoading(false);
      },
    });
  }
}
