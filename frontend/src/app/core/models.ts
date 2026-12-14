export type NivelExperiencia = 'principiante' | 'intermedio' | 'avanzado';
export type ObjetivoEntrenamiento =
  | 'fuerza'
  | 'resistencia'
  | 'movilidad'
  | 'acondicionamiento_general';
export type LugarEntrenamiento = 'casa' | 'gimnasio';
export type TipoEjercicio =
  | 'fuerza'
  | 'cardio_resistencia'
  | 'movilidad'
  | 'core'
  | 'funcional';
export type BarreraConstancia =
  | 'falta_tiempo'
  | 'fatiga_energia'
  | 'falta_espacio_equipo'
  | 'olvido_organizacion'
  | 'desmotivacion';

export interface PerfilUsuario {
  edad?: number | null;
  nivel_experiencia: NivelExperiencia;
  objetivo: ObjetivoEntrenamiento;
  lugar_entrenamiento: LugarEntrenamiento;
  dias_disponibles_semana: number;
  tiempo_max_sesion_min: number;
  equipamiento_disponible: string[];
  motivacion: number;
  barreras_principales: BarreraConstancia[];
}

export interface RestriccionesProfesionales {
  frecuencia_semanal_objetivo: number;
  frecuencia_semanal_maxima?: number | null;
  duracion_max_sesion_min: number;
  tipos_ejercicio_permitidos?: TipoEjercicio[];
  tipos_ejercicio_excluidos?: TipoEjercicio[];
  observaciones_adicionales?: string | null;
}

export interface CreatePlanRequest {
  duracion_semanas: number;
  perfil: PerfilUsuario;
  restricciones_profesionales: RestriccionesProfesionales;
}

export interface EjercicioPlan {
  ejercicio_id: string;
  nombre: string;
  descripcion_breve: string;
  categoria_muscular: string;
  series: number;
  repeticiones_o_duracion: string;
  descanso_segundos: number;
  instrucciones_basicas: string;
  imagen_url: string;
  video_url: string;
}

export interface SesionPlan {
  session_id: string;
  dia_semana_sugerido: number;
  duracion_estimada_min: number;
  ejercicios: EjercicioPlan[];
}

export interface SemanaPlan {
  numero_semana: number;
  sesiones: SesionPlan[];
}

export interface EstimacionAdherencia {
  estado: 'disponible' | 'no_disponible';
  indicador_numerico: number | null;
  categoria_orientativa: 'Baja' | 'Media' | 'Alta' | 'No disponible';
  origen: 'sagemaker_xgboost' | 'no_disponible';
  aviso_transparencia: string;
  mensaje_estado?: string | null;
}

export interface RecomendacionItem {
  titulo: string;
  categoria: 'organizacion_horarios' | 'manejo_barreras' | 'constancia';
  detalle: string;
}

export interface RecomendacionesPlan {
  origen: 'bedrock_nova_micro' | 'respaldo_determinista';
  items: RecomendacionItem[];
}

export interface PlanResponse {
  plan_id: string;
  creado_en: string;
  duracion_semanas: number;
  perfil: PerfilUsuario;
  restricciones_profesionales: RestriccionesProfesionales;
  semanas: SemanaPlan[];
  estimacion_adherencia: EstimacionAdherencia;
  recomendaciones: RecomendacionesPlan;
}
