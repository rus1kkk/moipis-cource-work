"""Функция проверки нормативных ограничений (разд. 4.4.6 документа).

Реализована на PL/pgSQL, как в отчёте, и вызывается из Python-слоя,
чтобы показать владение хранимыми функциями PostgreSQL.
"""
from django.db import migrations

SQL = """
CREATE OR REPLACE FUNCTION check_parameter_value(
    p_model_parameter_id BIGINT,
    p_value NUMERIC
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
DECLARE
    v_min NUMERIC(14,3);
    v_max NUMERIC(14,3);
BEGIN
    SELECT min_value, max_value
    INTO v_min, v_max
    FROM equipment_parameterrestriction
    WHERE model_parameter_id = p_model_parameter_id
    ORDER BY id
    LIMIT 1;

    IF v_min IS NULL AND v_max IS NULL THEN
        RETURN TRUE;
    END IF;

    IF v_min IS NOT NULL AND p_value < v_min THEN
        RETURN FALSE;
    END IF;

    IF v_max IS NOT NULL AND p_value > v_max THEN
        RETURN FALSE;
    END IF;

    RETURN TRUE;
END;
$$;
"""

REVERSE_SQL = "DROP FUNCTION IF EXISTS check_parameter_value(BIGINT, NUMERIC);"


class Migration(migrations.Migration):
    dependencies = [
        ("maintenance", "0001_initial"),
        ("equipment", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(SQL, reverse_sql=REVERSE_SQL),
    ]
