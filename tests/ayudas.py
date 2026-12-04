"""Datos de prueba compartidos por varios archivos de tests.

Es un módulo normal (no conftest.py) porque se usa también fuera de los tests,
en constantes de módulo, donde las fixtures de pytest no se pueden usar.
"""


def sesion(tipo="pista", hora="19:00", duracion=90, intensidad="media", rpe=None) -> dict:
    """Datos de una sesión correcta. Cambia solo lo que el test necesite, por nombre:
    sesion(hora="10:00"), sesion(intensidad=None, rpe=8)...
    Pasar None equivale a no dar ese campo."""
    return {"tipo": tipo, "hora": hora, "duracion_min": duracion, "intensidad": intensidad, "rpe": rpe}
