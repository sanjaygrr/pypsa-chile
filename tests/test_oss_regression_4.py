import pytest
from openpyxl import Workbook

from pypsa_chile.parse import read_capacity_by_region


def test_read_capacity_by_region_missing_capacity_sheet(tmp_path):
    path = tmp_path / "resumen.xlsx"
    workbook = Workbook()
    workbook.active.title = "Resumen de Capacidad"
    workbook.save(path)

    with pytest.raises((ValueError, StopIteration)) as error:
        read_capacity_by_region(path)

    assert isinstance(error.value, ValueError)
    message = str(error.value)
    assert str(path) in message
    assert "no worksheet name starts with 'Capacidad'" in message
