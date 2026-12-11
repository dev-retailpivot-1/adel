"""Demo de la Fase 6 (puerta de salida): informe de validación del piloto.

Los datos son SINTÉTICOS y sirven solo para demostrar el formato del informe.
No deben usarse como resultados reales.

Ejecutar: python demo_fase6.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.validation.calibration import calibrate_evaluator
from app.validation.pilot import PilotStudy
from app.validation.report import (
    analyze_predictive_validity,
    analyze_false_positives,
    generate_report,
)


def main():
    print("=" * 72)
    print("DEMO FASE 6 - Informe de validación (datos sintéticos)")
    print("=" * 72)
    print("NOTA: los datos son sintéticos; no son resultados reales.\n")

    # 1. Piloto (datos sintéticos)
    study = PilotStudy()
    for i in range(1, 21):
        study.add_pre_post(f"stu_{i}", pre_score=0.30 + (i % 5) * 0.02, post_score=0.65 + (i % 5) * 0.03)
    for i in range(1, 21):
        retained = i % 4 != 0  # 75% de retención
        study.add_retention(f"stu_{i}", "Dominado", "Dominado" if retained else "Transferido")
    for dimension in ["valor", "expectativa", "pertenencia"]:
        for response in [3, 4, 4, 5, 4, 3, 5, 4, 4, 5]:
            study.add_survey_response(dimension, response)

    # 2. Calibración del evaluador (datos sintéticos)
    llm_scores = [1, 2, 3, 2, 1, 3, 2, 2, 3, 1, 2, 3, 2, 1, 3, 2, 2, 3, 1, 2]
    human_scores = [1, 2, 3, 2, 1, 3, 2, 3, 3, 1, 2, 3, 2, 1, 3, 2, 2, 3, 1, 2]
    calibration = calibrate_evaluator(llm_scores, human_scores, threshold=0.6)

    # 3. Validez predictiva (datos sintéticos)
    system_states = ["Expuesto", "Practicado", "Demostrado", "Transferido", "Retenido", "Dominado"] * 3
    teacher_evaluations = [1, 2, 3, 4, 5, 6] * 3
    predictive = analyze_predictive_validity(system_states, teacher_evaluations)

    # 4. Falsos positivos (datos sintéticos)
    false_positives = analyze_false_positives(
        [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
        [0, 0, 0, 0, 0, 0, 0, 0, 1, 0],
    )

    # 5. Reporte
    report = generate_report(
        study,
        calibration,
        predictive_validity=predictive,
        false_positives=false_positives,
        limitations=[
            "Muestra sintética de 20 estudiantes; no representa la población piloto.",
            "La calibración del evaluador usa un solo juez; se requieren al menos dos.",
            "La validez predictiva usa una tarea sintética, no la tarea real del docente ciego.",
            "No se midió la retención a 60 o 90 días.",
        ],
        decisions=[
            "Ejecutar el piloto real con 10–30 estudiantes.",
            "Calibrar el evaluador contra al menos dos jueces humanos.",
            "Definir la tarea de transferencia real evaluada por el docente ciego.",
            "Ampliar la retención a 60 y 90 días.",
        ],
    )

    print(report.to_markdown())
    print("\n" + "=" * 72)
    print("Informe generado. Datos sintéticos: no usar como resultados reales.")
    print("=" * 72)


if __name__ == "__main__":
    main()
