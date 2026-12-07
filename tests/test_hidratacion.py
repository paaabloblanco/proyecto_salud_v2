from datetime import time

import pytest

from app.hidratacion import (
    BASE_DIARIA,
    hidratacion_dia,
    hidratacion_sesion,
    restar_horas,
)
from app.modelos import Dia, Sesion
from tests.ayudas import sesion


# --- restar_horas ---

def test_restar_horas_normal():
    assert restar_horas(time(19, 0), 4) == (time(15, 0), False)


def test_restar_horas_conserva_los_minutos():
    assert restar_horas(time(20, 30), 2) == (time(18, 30), False)


def test_restar_horas_justo_a_medianoche_no_es_dia_anterior():
    assert restar_horas(time(4, 0), 4) == (time(0, 0), False)


def test_restar_horas_cruza_medianoche():
    assert restar_horas(time(1, 0), 4) == (time(21, 0), True)


def test_restar_horas_desde_las_00_00():
    assert restar_horas(time(0, 0), 2) == (time(22, 0), True)


# --- hidratacion_sesion ---

def test_antes_ml_es_5_a_7_por_kg():
    h = hidratacion_sesion(Sesion(**sesion()), peso_kg=70)
    assert h.antes_ml.minimo == pytest.approx(350)
    assert h.antes_ml.maximo == pytest.approx(490)


def test_antes_ml_con_peso_decimal():
    h = hidratacion_sesion(Sesion(**sesion()), peso_kg=72.5)
    assert h.antes_ml.minimo == pytest.approx(362.5)
    assert h.antes_ml.maximo == pytest.approx(507.5)


def test_franja_antes_entre_4_y_2_horas():
    h = hidratacion_sesion(Sesion(**sesion(hora="19:30")), peso_kg=70)
    assert h.antes_desde == time(15, 30)
    assert h.antes_hasta == time(17, 30)
    assert h.antes_dia_anterior is False


def test_sesion_de_madrugada_marca_dia_anterior():
    h = hidratacion_sesion(Sesion(**sesion(hora="01:00", duracion=60)), peso_kg=70)
    assert h.antes_desde == time(21, 0)
    assert h.antes_hasta == time(23, 0)
    assert h.antes_dia_anterior is True


def test_durante_incluye_el_2_por_ciento_del_peso():
    h = hidratacion_sesion(Sesion(**sesion()), peso_kg=70)
    assert "1.4 kg" in h.durante


def test_durante_en_pista_habla_de_los_cambios():
    h = hidratacion_sesion(Sesion(**sesion(tipo="pista")), peso_kg=70)
    assert "cambio" in h.durante


def test_durante_en_partido_habla_de_los_cambios():
    h = hidratacion_sesion(Sesion(**sesion(tipo="partido")), peso_kg=70)
    assert "cambio" in h.durante


def test_durante_en_gimnasio_no_habla_de_cambios():
    h = hidratacion_sesion(Sesion(**sesion(tipo="gimnasio")), peso_kg=70)
    assert "cambio" not in h.durante
    assert "descansos" in h.durante


def test_despues_menciona_algo_salado():
    h = hidratacion_sesion(Sesion(**sesion()), peso_kg=70)
    assert "salado" in h.despues


# --- hidratacion_dia ---

def test_dia_sin_sesiones_no_tiene_hidratacion():
    assert hidratacion_dia(Dia(), peso_kg=70) == []


def test_dia_con_dos_sesiones_da_dos_orientaciones_en_orden():
    dia = Dia(sesiones=[
        Sesion(**sesion(tipo="gimnasio", hora="10:00", duracion=60)),
        Sesion(**sesion(tipo="pista", hora="19:00")),
    ])
    resultado = hidratacion_dia(dia, peso_kg=70)
    assert len(resultado) == 2
    assert resultado[0].antes_desde == time(6, 0)
    assert resultado[1].antes_desde == time(15, 0)


def test_base_diaria_es_el_rango_de_la_efsa():
    assert "2–2,5 L" in BASE_DIARIA
