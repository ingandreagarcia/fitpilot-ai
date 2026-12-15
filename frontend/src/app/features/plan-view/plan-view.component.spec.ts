import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { PlanResponse } from '../../core/models';
import { PlanStateService } from '../../core/plan-state.service';
import { PlanViewComponent } from './plan-view.component';

describe('PlanViewComponent', () => {
  const basePlan: PlanResponse = {
    plan_id: '00000000-0000-0000-0000-000000000001',
    creado_en: '2026-12-13T00:00:00Z',
    duracion_semanas: 1,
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
    },
    semanas: [
      {
        numero_semana: 1,
        sesiones: [
          {
            session_id: 's1-d1',
            dia_semana_sugerido: 1,
            duracion_estimada_min: 18,
            ejercicios: [
              {
                ejercicio_id: 'ex-sentadilla-corporal',
                nombre: 'Sentadilla con peso corporal',
                descripcion_breve: 'Tren inferior',
                categoria_muscular: 'tren_inferior',
                series: 3,
                repeticiones_o_duracion: '12 repeticiones',
                descanso_segundos: 60,
                instrucciones_basicas: 'Espalda neutra.',
                imagen_url: 'https://example.invalid/catalog/images/ex-sentadilla-corporal.svg',
                video_url: 'https://www.youtube.com/watch?v=aclHkVaku9U',
              },
            ],
          },
        ],
      },
    ],
    estimacion_adherencia: {
      estado: 'disponible',
      indicador_numerico: 76,
      categoria_orientativa: 'Alta',
      origen: 'sagemaker_xgboost',
      aviso_transparencia: 'Modelo experimental entrenado con datos sintéticos.',
      mensaje_estado: null,
    },
    recomendaciones: {
      origen: 'bedrock_nova_micro',
      items: [
        { titulo: 'Agenda fija', categoria: 'organizacion_horarios', detalle: 'Reserva 30 minutos.' },
        { titulo: 'Sin fricción', categoria: 'manejo_barreras', detalle: 'Prepara tu espacio.' },
        { titulo: 'Constancia', categoria: 'constancia', detalle: 'Prioriza la regularidad.' },
      ],
    },
  };

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PlanViewComponent],
      providers: [provideRouter([]), PlanStateService],
    }).compileComponents();
  });

  it('renders available adherence score, transparency notice, recommendations, image, and YouTube link', () => {
    const state = TestBed.inject(PlanStateService);
    state.setPlan(basePlan);

    const fixture = TestBed.createComponent(PlanViewComponent);
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;

    expect(el.querySelector('.score-value')?.textContent?.trim()).toBe('76');
    expect(el.querySelector('.score-cat')?.textContent?.trim()).toBe('Alta');
    expect(el.querySelector('.notice')?.textContent).toContain('datos sintéticos');
    expect(el.querySelectorAll('.recs-list li').length).toBe(3);

    const img = el.querySelector('img.exercise-img') as HTMLImageElement | null;
    expect(img?.getAttribute('src')).toBe(
      'https://example.invalid/catalog/images/ex-sentadilla-corporal.svg'
    );
    const link = el.querySelector('a.video-link') as HTMLAnchorElement | null;
    expect(link?.getAttribute('href')).toBe('https://www.youtube.com/watch?v=aclHkVaku9U');
  });

  it('renders unavailable adherence state without inventing numeric scores', () => {
    const state = TestBed.inject(PlanStateService);
    state.setPlan({
      ...basePlan,
      estimacion_adherencia: {
        estado: 'no_disponible',
        indicador_numerico: null,
        categoria_orientativa: 'No disponible',
        origen: 'no_disponible',
        aviso_transparencia: 'Modelo experimental entrenado con datos sintéticos.',
        mensaje_estado: 'Estimación experimental no disponible temporalmente.',
      },
    });

    const fixture = TestBed.createComponent(PlanViewComponent);
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;

    expect(el.querySelector('.score-value')).toBeNull();
    expect(el.querySelector('.unavailable-msg')?.textContent).toContain(
      'Estimación experimental no disponible temporalmente.'
    );
    expect(el.querySelector('.notice')?.textContent).toContain('datos sintéticos');
  });

  it('switches weeks via horizontal tabs without stacking all weeks vertically', () => {
    const state = TestBed.inject(PlanStateService);
    state.setPlan({
      ...basePlan,
      duracion_semanas: 2,
      semanas: [
        basePlan.semanas[0],
        {
          numero_semana: 2,
          sesiones: [
            {
              session_id: 's2-d1',
              dia_semana_sugerido: 2,
              duracion_estimada_min: 22,
              ejercicios: [
                {
                  ...basePlan.semanas[0].sesiones[0].ejercicios[0],
                  ejercicio_id: 'ex-plancha-frontal',
                  nombre: 'Plancha frontal controlada',
                },
              ],
            },
          ],
        },
      ],
    });

    const fixture = TestBed.createComponent(PlanViewComponent);
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;

    const tabs = el.querySelectorAll<HTMLButtonElement>('.week-tab');
    expect(tabs.length).toBe(2);
    expect(el.textContent).toContain('Sentadilla con peso corporal');
    expect(el.textContent).not.toContain('Plancha frontal controlada');

    tabs[1].click();
    fixture.detectChanges();
    expect(el.textContent).toContain('Plancha frontal controlada');
    expect(el.textContent).not.toContain('Sentadilla con peso corporal');
  });
});
