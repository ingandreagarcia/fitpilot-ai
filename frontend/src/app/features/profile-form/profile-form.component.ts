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
  templateUrl: './profile-form.component.html',
  styleUrl: './profile-form.component.css',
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
      this.state.setError(
        'Revisa los campos de tu perfil (equipamiento, entre 1 y 4 barreras, días, tiempo, motivación y edad si la indicaste) antes de continuar.'
      );
      return;
    }
    this.state.setError(null);
    this.currentStep.set(2);
    window.scrollTo?.({ top: 0, behavior: 'smooth' });
  }

  prevStep(): void {
    this.state.setError(null);
    this.currentStep.set(1);
    window.scrollTo?.({ top: 0, behavior: 'smooth' });
  }

  onFormSubmit(): void {
    if (this.currentStep() === 1) {
      this.nextStep();
      return;
    }
    this.submit();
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
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      this.state.setError(
        'Revisa los campos obligatorios antes de generar el plan.'
      );
      return;
    }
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
