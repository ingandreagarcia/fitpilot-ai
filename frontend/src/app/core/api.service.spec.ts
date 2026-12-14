import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ApiService, resolveApiBaseUrl } from './api.service';
import { CreatePlanRequest, PlanResponse } from './models';

describe('ApiService', () => {
  const win = window as unknown as { __FITPILOT_API_URL__?: string };
  let previousApiUrl: string | undefined;

  beforeEach(() => {
    previousApiUrl = win.__FITPILOT_API_URL__;
    win.__FITPILOT_API_URL__ = 'https://oomd4logaa.execute-api.us-east-2.amazonaws.com/';

    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
  });

  afterEach(() => {
    TestBed.inject(HttpTestingController).verify();
    win.__FITPILOT_API_URL__ = previousApiUrl;
  });

  it('normalizes empty, whitespace, and trailing-slash API base URLs', () => {
    expect(resolveApiBaseUrl(undefined)).toBe('http://localhost:8000');
    expect(resolveApiBaseUrl('')).toBe('http://localhost:8000');
    expect(resolveApiBaseUrl('   ')).toBe('http://localhost:8000');
    expect(resolveApiBaseUrl('https://api.example.com/')).toBe('https://api.example.com');
    expect(resolveApiBaseUrl('https://api.example.com///')).toBe('https://api.example.com');
    expect(resolveApiBaseUrl('https://oomd4logaa.execute-api.us-east-2.amazonaws.com')).toBe(
      'https://oomd4logaa.execute-api.us-east-2.amazonaws.com'
    );
  });

  it('calls GET /demo-profile and POST /plans against normalized baseUrl', () => {
    const service = TestBed.inject(ApiService);
    const httpMock = TestBed.inject(HttpTestingController);

    const demoPayload: CreatePlanRequest = {
      duracion_semanas: 2,
      perfil: {
        edad: 32,
        nivel_experiencia: 'principiante',
        objetivo: 'acondicionamiento_general',
        lugar_entrenamiento: 'casa',
        dias_disponibles_semana: 4,
        tiempo_max_sesion_min: 30,
        equipamiento_disponible: ['sin_equipo'],
        motivacion: 7,
        barreras_principales: ['falta_tiempo'],
      },
      restricciones_profesionales: {
        frecuencia_semanal_objetivo: 3,
        frecuencia_semanal_maxima: 4,
        duracion_max_sesion_min: 30,
        tipos_ejercicio_permitidos: [],
        tipos_ejercicio_excluidos: [],
        observaciones_adicionales: null,
      },
    };

    service.getDemoProfile().subscribe((res) => {
      expect(res.duracion_semanas).toBe(2);
    });
    const demoReq = httpMock.expectOne(
      'https://oomd4logaa.execute-api.us-east-2.amazonaws.com/demo-profile'
    );
    expect(demoReq.request.method).toBe('GET');
    demoReq.flush(demoPayload);

    const mockPlan = { plan_id: 'plan-1', duracion_semanas: 2 } as PlanResponse;
    service.createPlan(demoPayload).subscribe((res) => {
      expect(res.plan_id).toBe('plan-1');
    });
    const planReq = httpMock.expectOne(
      'https://oomd4logaa.execute-api.us-east-2.amazonaws.com/plans'
    );
    expect(planReq.request.method).toBe('POST');
    planReq.flush(mockPlan);
  });
});
