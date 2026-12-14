El Agente #5 revisó el PR #11 y lo aprueba. Refuerza dos pruebas que no detectan un error si alguien lo introduce:

1. **CA-27, `tests/unit/test_db.py`.** Todos los reclamos de la prueba están sin área, así que cambiar `+=` por `=` en `metricas()` no la hace fallar. Crea los reclamos con áreas alternadas, sin perder las cifras de CA-27.
2. **Hora local, `tests/unit/test_reglas.py`.** `test_ahora_es_la_hora_local_con_zona` también pasa con la hora UTC. Fija una zona con `monkeypatch.setenv("TZ", "EST5")` y `time.tzset()`, comprueba que la hora termina en `-05:00` y restaura la zona al final aunque la prueba falle.

Para cada una, introduce el error que debe detectar, comprueba que la prueba falla, deshazlo y comprueba que pasa.

No cambies el código de `app/`. El tercer hallazgo, los 404 y 405 en inglés de rutas que no existen, no se corrige: queda fuera del contrato.

Haz un commit con un mensaje que empiece con `[Agente #3]` y la misma línea `Co-Authored-By`. No hagas push. Reporta el hash y el resultado de las pruebas.
