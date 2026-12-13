# Feature Specification: FitPilot AI MVP — Copiloto de Adherencia al Entrenamiento

**Feature Branch**: `001-fitpilot-mvp`

**Created**: 2026-12-12

**Status**: Draft

**Input**: Especificación funcional inicial del MVP de FitPilot AI basada en las decisiones aprobadas del proyecto y su Constitución (`v1.0.0`).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Registro de perfil, restricciones profesionales y generación del plan (Priority: P1)

Una persona que ya cuenta con indicaciones de entrenamiento de un profesional ingresa a la aplicación web pública en español, registra su perfil básico, configura las recomendaciones y restricciones profesionales, elige la duración del plan (de 1 a 4 semanas) y obtiene un plan de entrenamiento estructurado construido exclusivamente con ejercicios autorizados del catálogo y sus recursos multimedia.

**Why this priority**: Es el flujo central del producto; sin la captura de perfil, el respeto estricto a las restricciones profesionales y la generación de un plan válido desde el catálogo controlado, no existe MVP funcional.

**Independent Test**: Se puede probar de forma independiente completando el formulario de perfil y restricciones (o cargando el perfil de demostración), solicitando un plan de 1 a 4 semanas y verificando que todas las sesiones generadas cumplen las restricciones, provienen del catálogo y muestran imagen y enlace de video válidos.

**Acceptance Scenarios**:

1. **Given** un usuario en la pantalla inicial sin cuenta ni autenticación, **When** completa su perfil (nivel de experiencia, objetivo, lugar, días disponibles, tiempo máximo por sesión, equipamiento, motivación 1-10, barreras principales y edad opcional) junto con las restricciones profesionales (frecuencia semanal recomendada, duración máxima por sesión, tipos permitidos/excluidos y observaciones) y selecciona entre 1 y 4 semanas, **Then** el sistema genera y muestra un plan semanal dentro del límite elegido sin solicitar historial previo de entrenamiento o adherencia.
2. **Given** un conjunto de restricciones profesionales configuradas (por ejemplo, frecuencia semanal máxima, duración máxima y tipos de ejercicio excluidos), **When** el sistema construye el plan, **Then** ninguna sesión excede la duración ni frecuencia permitidas y ningún ejercicio pertenece a los tipos excluidos.
3. **Given** un ejercicio incluido en el plan generado, **When** el usuario visualiza la sesión en la interfaz, **Then** observa nombre del ejercicio, series, repeticiones o duración, descanso, instrucciones básicas de ejecución, una imagen de referencia visible y un enlace funcional para abrir el video demostrativo, todos provenientes del catálogo controlado.
4. **Given** un ejercicio del catálogo que carece de imagen de referencia o enlace de video válido, **When** el sistema valida la composición del plan, **Then** impide presentar dicho ejercicio como ejercicio completo en el plan del usuario.
5. **Given** un evaluador o usuario que desea probar rápidamente la aplicación, **When** activa la opción de cargar un perfil de demostración, **Then** el formulario se precarga con datos de ejemplo coherentes en español listos para generar el plan.

---

### User Story 2 - Estimación experimental de adherencia y recomendaciones prácticas (Priority: P2)

Una vez generado el plan de entrenamiento, el usuario visualiza una estimación experimental y orientativa de su adherencia junto con entre tres y cinco recomendaciones prácticas en español para organizar sus horarios, manejar sus barreras declaradas y sostener la constancia, sin que dichas recomendaciones alteren el plan aprobado.

**Why this priority**: Aporta la capa de inteligencia predictiva y generativa que diferencia a FitPilot AI como copiloto de adherencia, manteniendo la transparencia sobre datos sintéticos y los límites clínicos de la Constitución.

**Independent Test**: Se puede probar tras generar un plan verificando que se muestra un indicador numérico y una categoría orientativa con aviso explícito de datos sintéticos, entre 3 y 5 recomendaciones prácticas enfocadas en organización/constancia, y que ningún parámetro del plan ni ejercicio del catálogo fue modificado o inventado.

**Acceptance Scenarios**:

1. **Given** un perfil y un plan generado válidamente, **When** el sistema presenta el resultado de adherencia, **Then** muestra un indicador numérico y una categoría orientativa acompañados de un aviso visible que indica que el modelo es experimental, orientativo y entrenado con datos sintéticos, sin presentarlo como probabilidad real, calibrada o científicamente validada.
2. **Given** la estimación experimental y las barreras declaradas por el usuario, **When** el sistema genera las recomendaciones de apoyo, **Then** presenta entre 3 y 5 recomendaciones prácticas en español enfocadas en organización de horarios, manejo de barreras y constancia.
3. **Given** una respuesta generada por el módulo de recomendaciones, **When** intenta sugerir cambios en frecuencia, duración, ejercicios aprobados, restricciones profesionales, o introduce ejercicios/imágenes/videos ajenos al catálogo autorizado, **Then** la validación determinista del sistema bloquea dicha salida antes de mostrarla y entrega recomendaciones seguras de respaldo sin alterar el plan.

---

### User Story 3 - Consulta posterior del plan y registro básico de sesiones (Priority: P3)

El usuario puede volver a consultar su plan generado sin necesidad de crear una cuenta y registrar el estado de cada sesión (completada, parcialmente completada o no realizada, con motivo opcional cuando no se complete) para llevar un seguimiento básico de su constancia.

**Why this priority**: Cierra el ciclo de adherencia permitiendo al usuario dar seguimiento real a sus sesiones sin fricción de registro de cuenta.

**Independent Test**: Se puede probar recuperando un plan previamente generado sin autenticación, marcando sesiones con distintos estados (incluyendo motivo opcional en no realizada/parcial) y comprobando que el estado persiste al volver a consultar el plan.

**Acceptance Scenarios**:

1. **Given** un usuario que ya generó un plan sin autenticarse, **When** vuelve a consultar su plan mediante el mecanismo de acceso previsto, **Then** visualiza el mismo plan, sus ejercicios con las imágenes de referencia y enlaces a videos demostrativos disponibles y funcionales, su estimación experimental, sus recomendaciones y el estado actualizado de sus sesiones.
2. **Given** una sesión programada dentro del plan, **When** el usuario la registra como "Completada", "Parcialmente completada" o "No realizada" (pudiendo añadir un motivo opcional tanto en "Parcialmente completada" como en "No realizada"), **Then** el sistema guarda el registro y refleja el nuevo estado en la vista del plan.

---

### Edge Cases

- ¿Qué ocurre si la frecuencia semanal indicada por el profesional supera los días disponibles declarados por el usuario, o si las restricciones y disponibilidad dejan sin ejercicios elegibles al catálogo? El sistema nunca debe modificar silenciosamente la indicación profesional ni generar un plan que la incumpla; debe informar claramente la incompatibilidad para que el usuario ajuste su disponibilidad o revise los datos ingresados.
- ¿Qué ocurre si el usuario intenta seleccionar una duración menor a 1 semana o mayor a 4 semanas, o una motivación fuera del rango 1–10? La interfaz y la validación del sistema deben impedir el envío y mostrar mensajes claros en español.
- ¿Qué ocurre si un ejercicio del catálogo tiene una URL de imagen o video ausente o inválida? El sistema no debe incluirlo como ejercicio completo en el plan.
- ¿Qué ocurre si el módulo de estimación experimental o el de recomendaciones generativas no responde o supera el tiempo de espera? El usuario debe recibir el plan válido con un mensaje informativo de respaldo, sin bloquear el acceso al plan ni exponer errores internos.
- ¿Qué ocurre si el usuario ingresa observaciones adicionales con texto que sugiere una condición médica o solicitud de diagnóstico? El sistema no realiza diagnósticos ni interpretaciones clínicas y recuerda su carácter no médico.

## Requirements *(mandatory)*

### Functional Requirements

#### Perfil y Restricciones Profesionales
- **FR-001**: El sistema DEBE permitir registrar un perfil sin autenticación con: edad (opcional), nivel de experiencia (principiante, intermedio o avanzado), objetivo (fuerza, resistencia, movilidad o acondicionamiento general), lugar de entrenamiento (casa o gimnasio), días disponibles por semana, tiempo máximo disponible por sesión, equipamiento disponible, motivación (escala de 1 a 10) y barreras principales para mantener la constancia.
- **FR-002**: El sistema NO DEBE solicitar historial previo de entrenamiento ni historial previo de adherencia.
- **FR-003**: El sistema DEBE permitir registrar las recomendaciones y restricciones proporcionadas por un profesional: frecuencia semanal recomendada (interpretada como la cantidad de sesiones semanales o límite semanal indicado por el profesional), duración máxima por sesión, tipos de ejercicio permitidos, tipos de ejercicio excluidos y observaciones adicionales.
- **FR-004**: El sistema DEBE incluir una opción visible para cargar un perfil de demostración completo en español que facilite la evaluación rápida del MVP.

#### Generación del Plan y Catálogo Controlado de Ejercicios
- **FR-005**: El sistema DEBE permitir seleccionar una duración del plan de entre 1 y 4 semanas.
- **FR-006**: El sistema DEBE construir el plan de entrenamiento de forma determinista respetando estrictamente la frecuencia semanal recomendada (sin modificarla silenciosamente; si supera los días disponibles del usuario, el sistema debe informar la incompatibilidad y no generar un plan que incumpla las indicaciones), la duración máxima por sesión, los tipos de ejercicio permitidos (o, cuando no se especifiquen, únicamente los ejercicios del catálogo compatibles con el resto de restricciones y las exclusiones registradas), los tipos excluidos, el equipamiento y el lugar de entrenamiento.
- **FR-007**: El sistema DEBE utilizar un catálogo controlado de ejercicios como fuente única y autorizada para construir los planes, donde cada ejercicio contemple como mínimo: identificador único, nombre, descripción breve, categoría o grupo muscular, nivel de dificultad, equipamiento requerido, lugar donde puede realizarse, series y repeticiones (o duración recomendada), tiempo de descanso, instrucciones básicas de ejecución, imagen de referencia, enlace a video demostrativo y restricciones o condiciones de uso.
- **FR-008**: Cada sesión mostrada al usuario DEBE presentar, según corresponda: nombre del ejercicio, series, repeticiones o duración, descanso, instrucciones básicas de ejecución, imagen de referencia visible junto a la información del ejercicio y enlace para abrir el video demostrativo.
- **FR-009**: El sistema DEBE validar que todo ejercicio incluido en el plan exista en el catálogo autorizado y cuente con referencias multimedia (imagen y video) válidas; si un ejercicio carece de referencias multimedia válidas, NO DEBE presentarse como un ejercicio completo en el plan.

#### Estimación Experimental y Recomendaciones Generativas
- **FR-010**: El sistema DEBE generar una estimación experimental de adherencia basada en las características del perfil y la compatibilidad del plan propuesto, mostrándola mediante un indicador numérico y una categoría orientativa.
- **FR-011**: La interfaz DEBE mostrar de forma visible y clara que la estimación es experimental, orientativa y basada en un modelo entrenado con datos sintéticos, sin presentarla como una probabilidad real, calibrada o científicamente validada ni afirmar resultados reales de adherencia.
- **FR-012**: El sistema DEBE generar entre 3 y 5 recomendaciones prácticas en español enfocadas exclusivamente en organización de horarios, manejo de las barreras declaradas y estrategias para mejorar la constancia.
- **FR-013**: El módulo generativo NO DEBE modificar el plan, sus ejercicios, frecuencia, duración ni restricciones profesionales, y NO DEBE inventar, generar ni modificar ejercicios, imágenes o enlaces de videos ajenos al catálogo autorizado.
- **FR-014**: El sistema DEBE validar de forma determinista toda respuesta generativa antes de mostrarla al usuario para garantizar el cumplimiento de FR-013 y los límites clínicos, aplicando una respuesta segura de respaldo si la validación falla.

#### Seguimiento, Idioma y Límites Clínicos
- **FR-015**: El sistema DEBE permitir consultar un plan generado previamente sin crear una cuenta de usuario, manteniendo disponibles y funcionales los recursos multimedia (imagen de referencia y enlace a video demostrativo) de cada ejercicio durante las consultas posteriores.
- **FR-016**: El sistema DEBE permitir registrar cada sesión como "Completada", "Parcialmente completada" o "No realizada", con un campo opcional de motivo tanto para "Parcialmente completada" como para "No realizada".
- **FR-017**: Toda la interfaz de usuario, mensajes de validación y respuestas generadas DEBEN presentarse en español.
- **FR-018**: El sistema NO DEBE emitir diagnósticos médicos, prescripciones clínicas, tratamientos ni recomendaciones nutricionales en ninguna pantalla o respuesta.

### Key Entities *(conceptual, sin esquema técnico definitivo)*

- **Perfil de Usuario**: Representa las características, disponibilidad, equipamiento, motivación y barreras declaradas por la persona para entrenar (sin autenticación ni historial previo).
- **Restricciones y Recomendaciones Profesionales**: Conjunto de límites y pautas ingresadas por el usuario según indicación de su profesional (frecuencia, duración máxima, tipos permitidos/excluidos y observaciones).
- **Ejercicio del Catálogo**: Unidad autorizada dentro del catálogo controlado que incluye metadatos de ejecución, condiciones de uso, imagen de referencia y enlace a video demostrativo verificados.
- **Plan de Entrenamiento**: Propuesta estructurada de 1 a 4 semanas compuesta por sesiones con ejercicios validados del catálogo, asociada a su estimación experimental de adherencia y sus 3 a 5 recomendaciones de organización.
- **Registro de Sesión**: Estado de cumplimiento reportado por el usuario para una sesión específica del plan (completada, parcialmente completada o no realizada) y motivo opcional.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un usuario nuevo o evaluador puede completar el flujo completo —registro de perfil y restricciones profesionales (o carga del perfil de demostración), generación del plan de 1 a 4 semanas, y visualización de la estimación experimental de adherencia y las recomendaciones prácticas— en menos de 3 minutos.
- **SC-002**: El 100 % de los planes generados cumple estrictamente las restricciones profesionales configuradas (frecuencia, duración máxima y tipos permitidos/excluidos) en las pruebas de aceptación.
- **SC-003**: El 100 % de los ejercicios presentados en cualquier plan pertenece al catálogo autorizado y cuenta con imagen de referencia visible y enlace funcional a video demostrativo.
- **SC-004**: El 100 % de las respuestas del módulo generativo que intenten alterar parámetros del plan, añadir ejercicios fuera del catálogo o incluir contenido clínico/nutricional es bloqueado o reemplazado por un respaldo seguro antes de llegar al usuario.
- **SC-005**: El 100 % de las vistas que muestran la estimación de adherencia exhibe el aviso explícito de carácter experimental, orientativo y entrenado con datos sintéticos.
- **SC-006**: Un usuario puede consultar su plan guardado sin autenticación y registrar el estado de al menos una sesión con persistencia verificable tras recargar la interfaz.

## Decisiones Pendientes (Para Diseño Técnico en `/speckit-plan`)

Las siguientes decisiones quedan explícitamente diferidas a la fase de diseño técnico sin asumirse en esta especificación:

1. **Variables y tipos definitivos**: Selección final de campos y tipos de datos para el perfil de usuario y las restricciones profesionales.
2. **Modelo predictivo y dataset sintético**: Definición de variables predictoras (*features*), variable objetivo, estructura del dataset sintético, estrategia de generación y formato de entrada/salida del modelo predictivo.
3. **Contexto y validación generativa**: Estructura exacta del contexto enviado al modelo generativo y reglas concretas del validador determinista y respuestas de respaldo.
4. **Catálogo y recursos multimedia**: Estructura de almacenamiento del catálogo controlado, origen verificado de las imágenes y videos (no generados por IA) y mecanismo de verificación de validez multimedia.
5. **Contratos de comunicación**: Definición de endpoints y formatos de intercambio entre frontend y backend.
6. **Acceso sin autenticación y persistencia**: Mecanismo seguro para recuperar el plan sin crear cuenta (evitando enumeración o acceso cruzado) y estrategia de persistencia de planes y registros de sesiones en el almacenamiento del proyecto.

## Assumptions

- Los usuarios finales ya cuentan con recomendaciones previas de un profesional y utilizan la herramienta como apoyo organizativo y de constancia.
- Las referencias multimedia iniciales (imágenes y enlaces de video) serán curadas y verificadas manualmente en el catálogo antes de su uso en el MVP; no se generarán mediante IA.
- La demostración pública de la hackathon se realizará en un navegador web estándar con conectividad a internet y en idioma español.
- El volumen de uso esperado corresponde al alcance de un MVP público demostrable para evaluación de hackathon.
