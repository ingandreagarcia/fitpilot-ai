import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { of, throwError } from 'rxjs';
import { ApiService } from '../../core/api.service';
import { CreatePlanRequest, PlanResponse } from '../../core/models';
import { PlanStateService } from '../../core/plan-state.service';
import { ProfileFormComponent } from './profile-form.component';

describe('ProfileFormComponent', () => {
  let apiSpy: jasmine.SpyObj<ApiService>;

  const demoPayload: CreatePlanRequest = {
    duracion_semanas: 2,
    perfil: {
      edad: 32,
      nivel_experiencia: 'principiante',
      objetivo: 'acondicionamiento_general',
      lugar_entrenamiento: 'casa',
      dias_disponibles_semana: 4,
      tiempo_max_sesion_min: 30,
      equipamiento_disponible: ['sin_equipo', 'colchoneta'],
      motivacion: 7,
      barreras_principales: ['falta_tiempo', 'olvido_organizacion'],
    },
    restricciones_profesionales: {
      frecuencia_semanal_objetivo: 3,
      frecuencia_semanal_maxima: 4,
      duracion_max_sesion_min: 30,
      tipos_ejercicio_permitidos: [],
      tipos_ejercicio_excluidos: [],
      observaciones_adicionales: 'Controlar técnica.',
    },
  };

  beforeEach(async () => {
    apiSpy = jasmine.createSpyObj<ApiService>('ApiService', ['getDemoProfile', 'createPlan']);

    await TestBed.configureTestingModule({
      imports: [ProfileFormComponent],
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: apiSpy },
        PlanStateService,
      ],
    }).compileComponents();
  });

  it('validates duracion_semanas between 1 and 4', () => {
    const fixture = TestBed.createComponent(ProfileFormComponent);
    const component = fixture.componentInstance;

    component.form.controls.duracion_semanas.setValue(0);
    expect(component.form.controls.duracion_semanas.valid).toBeFalse();

    component.form.controls.duracion_semanas.setValue(5);
    expect(component.form.controls.duracion_semanas.valid).toBeFalse();

    component.form.controls.duracion_semanas.setValue(3);
    expect(component.form.controls.duracion_semanas.valid).toBeTrue();
  });

  it('patches form when loading demo profile', () => {
    apiSpy.getDemoProfile.and.returnValue(of(demoPayload));
    const fixture = TestBed.createComponent(ProfileFormComponent);
    const component = fixture.componentInstance;

    component.loadDemoProfile();

    expect(apiSpy.getDemoProfile).toHaveBeenCalled();
    expect(component.form.get('perfil.dias_disponibles_semana')?.value).toBe(4);
    expect(component.form.get('restricciones_profesionales.frecuencia_semanal_objetivo')?.value).toBe(3);
  });

  it('displays Spanish error message when API returns 422', () => {
    apiSpy.createPlan.and.returnValue(
      throwError(() => ({ error: { message: 'Frecuencia incompatible con disponibilidad.' } }))
    );
    const fixture = TestBed.createComponent(ProfileFormComponent);
    const component = fixture.componentInstance;
    const state = TestBed.inject(PlanStateService);

    component.submit();
    fixture.detectChanges();

    expect(state.errorMessage()).toBe('Frecuencia incompatible con disponibilidad.');
    const alertEl = fixture.nativeElement.querySelector('.alert-error');
    expect(alertEl?.textContent).toContain('Frecuencia incompatible con disponibilidad.');
  });

  it('navigates to /plan on successful plan creation', () => {
    const mockPlan: PlanResponse = {
      ...demoPayload,
      plan_id: '00000000-0000-0000-0000-000000000001',
      creado_en: '2026-12-13T00:00:00Z',
      semanas: [],
      estimacion_adherencia: {
        estado: 'no_disponible',
        indicador_numerico: null,
        categoria_orientativa: 'No disponible',
        origen: 'no_disponible',
        aviso_transparencia: 'Aviso experimental',
        mensaje_estado: 'No disponible temporalmente.',
      },
      recomendaciones: {
        origen: 'respaldo_determinista',
        items: [
          { titulo: 'R1', categoria: 'constancia', detalle: 'D1' },
          { titulo: 'R2', categoria: 'constancia', detalle: 'D2' },
          { titulo: 'R3', categoria: 'constancia', detalle: 'D3' },
        ],
      },
    };
    apiSpy.createPlan.and.returnValue(of(mockPlan));
    const fixture = TestBed.createComponent(ProfileFormComponent);
    const router = TestBed.inject(Router);
    const navSpy = spyOn(router, 'navigate');

    fixture.componentInstance.submit();

    expect(navSpy).toHaveBeenCalledWith(['/plan']);
  });

  it('validates barreras_principales count 1..4 and normalizes empty optional fields to null', () => {
    apiSpy.createPlan.and.returnValue(of({ plan_id: 'plan-norm' } as PlanResponse));
    const fixture = TestBed.createComponent(ProfileFormComponent);
    const component = fixture.componentInstance;

    const barrerasCtrl = component.form.controls.perfil.controls.barreras_principales;
    barrerasCtrl.setValue([]);
    expect(barrerasCtrl.valid).toBeFalse();

    barrerasCtrl.setValue([
      'falta_tiempo',
      'fatiga_energia',
      'falta_espacio_equipo',
      'olvido_organizacion',
      'desmotivacion',
    ]);
    expect(barrerasCtrl.valid).toBeFalse();

    barrerasCtrl.setValue(['falta_tiempo', 'desmotivacion']);
    expect(barrerasCtrl.valid).toBeTrue();

    component.form.controls.perfil.controls.edad.setValue('' as unknown as null);
    component.form.controls.restricciones_profesionales.controls.frecuencia_semanal_maxima.setValue(
      '' as unknown as null
    );
    component.form.controls.restricciones_profesionales.controls.observaciones_adicionales.setValue('   ');

    component.submit();

    const sentPayload = apiSpy.createPlan.calls.mostRecent().args[0];
    expect(sentPayload.perfil.edad).toBeNull();
    expect(sentPayload.restricciones_profesionales.frecuencia_semanal_maxima).toBeNull();
    expect(sentPayload.restricciones_profesionales.observaciones_adicionales).toBeNull();
  });

  it('renders single excluded-exercises list with hint on step 2 and submits empty tipos_ejercicio_permitidos', () => {
    apiSpy.createPlan.and.returnValue(of({ plan_id: 'plan-excl' } as PlanResponse));
    const fixture = TestBed.createComponent(ProfileFormComponent);
    const component = fixture.componentInstance;
    component.nextStep();
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;

    expect(el.textContent).toContain('Seleccione solo los ejercicios que su entrenador ha excluido');
    expect(el.textContent).toContain('Si no le han restringido ningún ejercicio, no seleccione nada.');
    expect(el.textContent).not.toContain('Tipos permitidos');

    component.submit();
    const emptyPayload = apiSpy.createPlan.calls.mostRecent().args[0];
    expect(emptyPayload.restricciones_profesionales.tipos_ejercicio_permitidos).toEqual([]);
    expect(emptyPayload.restricciones_profesionales.tipos_ejercicio_excluidos).toEqual([]);

    component.toggleArrayValue('restricciones_profesionales', 'tipos_ejercicio_excluidos', 'fuerza');
    component.submit();
    const excludedPayload = apiSpy.createPlan.calls.mostRecent().args[0];
    expect(excludedPayload.restricciones_profesionales.tipos_ejercicio_permitidos).toEqual([]);
    expect(excludedPayload.restricciones_profesionales.tipos_ejercicio_excluidos).toEqual([
      'fuerza',
    ]);
  });

  it('navigates between step 1 (Siguiente) and step 2 (Anterior / Generar) and shows loading overlay', () => {
    const fixture = TestBed.createComponent(ProfileFormComponent);
    const component = fixture.componentInstance;
    const state = TestBed.inject(PlanStateService);
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;

    expect(component.currentStep()).toBe(1);
    expect(el.textContent).toContain('Siguiente');
    expect(el.textContent).not.toContain('Generar plan personalizado');

    component.nextStep();
    fixture.detectChanges();
    expect(component.currentStep()).toBe(2);
    expect(el.textContent).toContain('Anterior');
    expect(el.textContent).toContain('Generar plan personalizado');

    state.setLoading(true);
    fixture.detectChanges();
    expect(el.querySelector('.loading-overlay')).not.toBeNull();
    expect(el.textContent).toContain('Generando tu plan personalizado...');

    state.setLoading(false);
    component.prevStep();
    fixture.detectChanges();
    expect(component.currentStep()).toBe(1);
  });

  it('collects step 1 and step 2 fields together and sends full payload to POST /plans before navigating to /plan', () => {
    apiSpy.createPlan.and.returnValue(of({ plan_id: 'plan-two-steps' } as PlanResponse));
    const fixture = TestBed.createComponent(ProfileFormComponent);
    const component = fixture.componentInstance;
    const router = TestBed.inject(Router);
    const navSpy = spyOn(router, 'navigate');
    fixture.detectChanges();

    component.form.controls.perfil.controls.edad.setValue(29);
    component.form.controls.perfil.controls.dias_disponibles_semana.setValue(5);
    component.onFormSubmit();
    fixture.detectChanges();

    expect(component.currentStep()).toBe(2);
    expect(apiSpy.createPlan).not.toHaveBeenCalled();

    component.form.controls.restricciones_profesionales.controls.frecuencia_semanal_objetivo.setValue(4);
    component.form.controls.duracion_semanas.setValue(3);
    component.toggleArrayValue('restricciones_profesionales', 'tipos_ejercicio_excluidos', 'movilidad');

    component.submit();

    expect(apiSpy.createPlan).toHaveBeenCalledTimes(1);
    const sent = apiSpy.createPlan.calls.mostRecent().args[0];
    expect(sent.perfil.edad).toBe(29);
    expect(sent.perfil.dias_disponibles_semana).toBe(5);
    expect(sent.restricciones_profesionales.frecuencia_semanal_objetivo).toBe(4);
    expect(sent.restricciones_profesionales.tipos_ejercicio_excluidos).toEqual(['movilidad']);
    expect(sent.duracion_semanas).toBe(3);
    expect(navSpy).toHaveBeenCalledWith(['/plan']);
  });
});
