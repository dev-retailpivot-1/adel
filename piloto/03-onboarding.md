# Piloto — Onboarding del estudiante

Pasos para incorporar a un estudiante al piloto.

## 1. Antes de la sesión

- [ ] Confirmar que el estudiante firmó el consentimiento.
- [ ] Asignar un seudónimo (`stu_<iniciales><número>`, p. ej. `stu_mr01`).
- [ ] Anotar el seudónimo en la hoja de control del piloto.
- [ ] Verificar que el sistema está arriba: `http://localhost:3000`.

## 2. Crear el estudiante

El estudiante se crea automáticamente al primer evento (diagnóstico). No hace falta darlos de alta.

Para registrar el seudónimo en la interfaz:

1. Abrir `http://localhost:3000/student`.
2. Escribir el seudónimo en el campo "Estudiante".
3. Pulsar **"Comenzar diagnóstico y contenido"**.

## 3. Flujo guiado (checklist del sistema)

| Paso | Acción del estudiante | Verificación |
|---|---|---|
| 1 | Diagnóstico inicial: escribe su modelo mental | `diagnostic_completed` x5 |
| 2 | Quiz adaptativo: al menos 3 respuestas correctas | `quiz_answer_submitted` correct |
| 3 | Tutor conversacional: una conversación o teach-back | `tutor_message_processed` |
| 4 | Simulación: al menos una decisión | `simulation_decision_made` |
| 5 | Transferencia: caso isomorfo superado | `transfer_case_completed` |
| 6 | Retención: re-test a +7 días (programado) | `retest_completed` |

## 4. Encuesta post-sesión

Administrar la encuesta de valor, expectativa y pertenencia (ver `04-encuesta.md`).

## 5. Registro de incidencias

Anotar cualquier problema en la hoja de control:

| Estudiante | Incidencia | Severidad | Resuelta |
|---|---|---|---|
| | | | |

## 6. Cierre de la sesión

- [ ] Verificar que el pasaporte muestra el checklist con los pasos completados.
- [ ] Anotar el estado final del LO.
- [ ] Programar el re-test a +7 días (si no se hizo automáticamente).
