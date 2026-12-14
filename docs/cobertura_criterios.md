# Cobertura de los criterios de aceptación

Qué prueba comprueba cada criterio de [`acceptance-criteria.md`](../specs/acceptance-criteria.md). Cada fila se verificó leyendo la prueba, no su nombre.

**Resumen al 2026-12-14:** hay 61 criterios. 49 los comprueba por completo la suite; 11 necesitan además mirar la pantalla, y uno, CA-35, se comprobó a mano con la API real de Claude. CA-59 a CA-61 también se miraron en Chrome, con un Clerk sustituido.

Los archivos están en `tests/unit/` (`test_reglas`, `test_db`, `test_politica`, `test_triage`, `test_flujo_n8n`) y en `tests/integration/` (los demás). Cuando un criterio tiene varias pruebas, la primera es la más directa.

| Estado | Significa |
|---|---|
| Pasa | Lo comprueba la suite, que corre en cada PR |
| Pasa + pantalla | La suite comprueba los datos; lo que se ve se comprobó a mano el 2026-12-14 ([detalle](#comprobación-a-mano-de-la-pantalla)) |
| A mano | No se puede automatizar; el resultado está enlazado |

## Crear y consultar

| Criterio | Prueba | Estado |
|---|---|---|
| CA-01 | `test_api`: `test_ca01_crear` · `test_db`: `test_ca01_crear_guarda_el_reclamo_pendiente` | Pasa |
| CA-02 | `test_api`: `test_ca02_la_descripcion_tiene_un_maximo`, `test_ca02_falta_un_campo_obligatorio` (los cuatro campos) y `test_ca02_un_texto_con_solo_espacios_cuenta_como_ausente` | Pasa |
| CA-03 | `test_db`: `test_ca03_la_cedula_y_la_factura_deben_ser_de_la_misma_compra` y `test_ca03_la_serie_debe_estar_en_la_factura` · `test_api`: `test_ca03_el_error_no_dice_que_dato_fallo` y `test_ca03_el_error_de_la_serie_no_dice_si_existe_en_otra_factura` | Pasa |
| CA-04 | `test_api`: `test_ca04_formato_de_cedula_factura_y_serie` y `test_ca04_acepta_minusculas_y_espacios` · `test_reglas`: las cuatro que empiezan por `test_ca04` | Pasa |
| CA-05 | `test_api`: `test_ca05_ca46_el_cliente_solo_recibe_lo_que_le_interesa` y `test_ca05_crear_no_admite_otros_campos` | Pasa |
| CA-06 | `test_api`: `test_ca06_listar_y_filtrar` | Pasa |
| CA-07 | `test_api`: `test_ca07_ver_el_detalle` | Pasa + pantalla |
| CA-08 | `test_api`: `test_ca08_reclamo_inexistente` (las cuatro operaciones) | Pasa |

## Modificar, estados, descartar y MCP

| Criterio | Prueba | Estado |
|---|---|---|
| CA-09 | `test_api`: `test_ca09_modificar_la_recomendacion` | Pasa |
| CA-10 | `test_api`: `test_ca10_ca15_ningun_campo_se_puede_vaciar` | Pasa |
| CA-11 | `test_api`: `test_ca11_corregir_area_y_urgencia` | Pasa |
| CA-12 | `test_api`: `test_ca12_campos_no_editables` (todos los campos del criterio) | Pasa |
| CA-13 | `test_api`: `test_ca13_una_edicion_con_un_valor_invalido_no_guarda_nada` | Pasa |
| CA-14 | `test_api`: `test_ca14_ca15_asignar_y_cambiar_de_tecnico` | Pasa |
| CA-15 | `test_api`: `test_ca14_ca15_asignar_y_cambiar_de_tecnico` (cambiar) y `test_ca10_ca15_ningun_campo_se_puede_vaciar` (dejar vacío) | Pasa |
| CA-16 | `test_api`: `test_ca16_atender_con_la_recomendacion_guardada_antes` y `test_ca16_atender_y_recomendar_en_la_misma_edicion` | Pasa |
| CA-17 | `test_api`: `test_ca17_atender_sin_recomendacion_final` | Pasa |
| CA-18 | `test_recorrido_demo`: `test_ca18_no_se_puede_saltar_ni_deshacer_un_paso` (las tres filas) | Pasa |
| CA-19 | `test_reglas`: `test_ca19_un_estado_final_no_admite_cambios` (todos los cambios en ambos estados) · `test_api`: `test_ca19_los_estados_finales_no_cambian` (`Descartado`) · `test_recorrido_api_y_mcp`: `test_la_persona_y_el_asistente_ven_y_respetan_lo_mismo` (`Atendido`) · `test_mcp`: `test_ca19_no_se_propone_en_un_estado_final` | Pasa |
| CA-20 | `test_api`: `test_ca20_descartar_conserva_el_reclamo` (`Asignado`) · `test_recorrido_demo`: `test_la_demo_de_principio_a_fin` (`Pendiente`) | Pasa |
| CA-21 | `test_mcp`: `test_ca21_proponer_una_recomendacion` (sobre un triage `claude` y sobre uno `simulado`) | Pasa |

## Cobertura y dashboards

| Criterio | Prueba | Estado |
|---|---|---|
| CA-22 | `test_flujo_triage`: `test_cobertura_segun_el_plazo[ca22]` | Pasa |
| CA-23 | `test_flujo_triage`: `test_cobertura_segun_el_plazo[ca23]` | Pasa |
| CA-24 | `test_flujo_triage`: `test_cobertura_segun_el_plazo`, casos `ca24-ultimo-dia` y `ca24-dia-siguiente` | Pasa |
| CA-25 | `test_flujo_triage`: `test_ca25_cuenta_la_fecha_del_reclamo_y_no_la_del_triage` | Pasa |
| CA-26 | `test_flujo_triage`: `test_ca26_falla_excluida_dentro_del_plazo` | Pasa |
| CA-27 | `test_db`: `test_ca27_indicadores_por_estado` (las cifras del criterio) · `test_api`: `test_ca27_ca28_metricas` | Pasa + pantalla |
| CA-28 | `test_db`: `test_ca28_reclamos_por_area` (las cifras del criterio) · `test_api`: `test_ca27_ca28_metricas` | Pasa + pantalla |
| CA-29 | `test_db` y `test_api`: `test_ca29_metricas_sin_datos` | Pasa + pantalla |
| CA-53 | `test_db`: `test_ca53_reclamos_por_dia_tecnico_tipo_y_urgencia` | Pasa |
| CA-54 | `test_db`: `test_ca54_limitar_el_periodo` · `test_api`: `test_ca54_el_periodo_llega_a_las_metricas` | Pasa |
| CA-55 | `test_db`: `test_ca55_filtrar_por_los_datos_de_las_graficas` · `test_api`: `test_ca55_los_filtros_llegan_a_la_lista` | Pasa + pantalla |

## Triage

| Criterio | Prueba | Estado |
|---|---|---|
| CA-30 | `test_flujo_triage`: `test_ca30_crear_no_espera_al_triage`. Claude no responde hasta que la prueba lo permite, en vez de tardar 10 s. Con 40 triages a la vez no se cumple: ver [error conocido](#error-conocido) | Pasa |
| CA-31 | `test_flujo_triage`: `test_ca31_triage_con_claude` | Pasa |
| CA-32 | `test_flujo_triage`: `test_ca32_el_triage_respeta_los_valores_manuales` | Pasa |
| CA-33 | `test_flujo_triage`: `test_ca33_repetir_el_triage` | Pasa |
| CA-34 | `test_flujo_triage`: `test_ca34_triage_en_un_estado_final` y `test_ca34_descartar_durante_el_triage` · `test_recorrido_decisiones`: `test_si_se_cierra_durante_el_triage_no_se_guarda_la_sugerencia` | Pasa |
| CA-35 | Manual, porque mide cómo clasifica Claude y las pruebas nunca llaman a la API real. El Coordinador lo comprobó el 2026-12-14: las cinco descripciones dieron la urgencia esperada, con una ejecución por cada una. Ver [`prueba_claude.md`](prueba_claude.md), casos 1 a 5 | A mano |

## Fallos de los servicios

| Criterio | Prueba | Estado |
|---|---|---|
| CA-36 | `test_recorrido_n8n`: `test_n8n_pide_el_triage_y_separa_la_urgencia_alta` · `test_flujo_triage`: `test_ca36_si_n8n_hace_el_triage_la_app_no_lo_repite` | Pasa |
| CA-37 | `test_flujo_triage`: `test_ca37_sin_n8n_configurado_no_se_le_avisa` y `test_ca37_si_n8n_no_hace_el_triage_lo_hace_la_app` (los otros tres casos) · `test_triage`: `test_avisar_n8n_envia_el_numero_y_la_direccion_del_triage` (el límite de 60 s) · `test_recorrido_n8n`: `test_si_n8n_falla_el_reclamo_recibe_un_solo_triage` | Pasa |
| CA-38 | `test_recorrido_caidas`: `test_un_servicio_de_ia_se_cae_y_vuelve` (sin clave y sin conexión) · `test_triage`: `test_ca38_una_falla_de_claude_lanza_fallaia_sin_reintentar` (error de la API y sin respuesta) · `test_flujo_triage`: `test_ca38_ca40_sin_claude_u_ollama_se_usa_el_modo_simulado` | Pasa |
| CA-39 | `test_flujo_triage`: `test_ca39_una_respuesta_invalida_se_descarta_completa` | Pasa |
| CA-40 | `test_recorrido_caidas`: `test_un_servicio_de_ia_se_cae_y_vuelve` · `test_flujo_triage`: `test_ca38_ca40_sin_claude_u_ollama_se_usa_el_modo_simulado` | Pasa |
| CA-41 | `test_reglas`: `test_ca41_decisiones_del_modo_simulado` (las ocho filas; recibe la vigencia ya calculada) · `test_flujo_triage`: `test_ca41_el_modo_simulado_calcula_la_vigencia` (la fila de `2025-12-13`, con su fecha) | Pasa |
| CA-42 | `test_recorrido_caidas`: `test_un_servicio_de_ia_se_cae_y_vuelve` (el dato `triage_origen`) | Pasa + pantalla |
| CA-43 | `test_flujo_triage`: `test_ca43_un_fallo_del_triage_no_pierde_el_reclamo` | Pasa |
| CA-44 | `test_flujo_triage`: `test_ca44_un_fallo_no_reemplaza_una_sugerencia_de_claude` · `test_recorrido_caidas`: `test_un_servicio_de_ia_se_cae_y_vuelve` | Pasa |

## Identidad, plazo, facturas y página pública

| Criterio | Prueba | Estado |
|---|---|---|
| CA-45 | `test_flujo_triage`: `test_ca45_claude_no_recibe_la_cedula_la_factura_ni_la_serie` · `test_reglas`: `test_ca45_tapa_la_identidad_escrita_de_otras_formas` · `test_mcp`: `test_ca45_ninguna_herramienta_muestra_la_cedula_la_factura_ni_la_serie` | Pasa |
| CA-46 | `test_api`: `test_ca05_ca46_el_cliente_solo_recibe_lo_que_le_interesa` | Pasa |
| CA-47 | `test_reglas`: `test_ca47_cada_tipo_tiene_su_plazo` · `test_politica`: `test_rn14_la_politica_dice_los_mismos_plazos_que_el_codigo` | Pasa |
| CA-48 | `test_api`: `test_ca48_el_cliente_consulta_cuanto_le_queda` y `test_ca48_consultar_no_dice_que_dato_fallo` · `test_reglas`: `test_rn35_cuanto_le_queda_a_la_garantia` (casos `ca48`) | Pasa + pantalla |
| CA-49 | `test_reglas`: `test_rn35_cuanto_le_queda_a_la_garantia` (casos `ca49`) | Pasa + pantalla |
| CA-50 | `test_api` y `test_db`: `test_ca50_ingresar_una_factura_y_reclamar_con_ella` | Pasa |
| CA-51 | `test_api`: las tres que empiezan por `test_ca51` · `test_db`: `test_ca51_una_factura_repetida_no_guarda_nada` | Pasa |
| CA-52 | `test_db`: `test_ca52_consultar_las_facturas` | Pasa |

## Personas y roles

Todas están en `test_personas`. Clerk se sustituye: las sesiones se firman con una clave creada en la prueba. No se prueba contra el Clerk real.

| Criterio | Prueba | Estado |
|---|---|---|
| CA-56 | `test_ca56_sin_sesion_no_se_ve_nada`, `test_ca56_una_sesion_invalida_no_entra` (ocho casos, entre ellos vencida y con otra firma), `test_ca56_hace_falta_un_rol` y `test_ca56_el_cliente_no_necesita_sesion`. `test_ca56_toda_ruta_nueva_debe_decidir_si_es_publica` avisa si se añade una ruta sin clasificar | Pasa |
| CA-57 | `test_ca57_el_supervisor_asigna_a_un_tecnico_de_la_lista` y `test_ca57_si_se_reasigna_cambia_de_manos` | Pasa |
| CA-58 | `test_ca58_el_tecnico_solo_ve_sus_casos` y `test_ca58_el_tecnico_atiende_su_caso` | Pasa |
| CA-59 | `test_ca59_el_tecnico_no_clasifica_ni_asigna_ni_descarta` y `test_ca59_lo_del_supervisor` | Pasa + pantalla |
| CA-60 | `test_ca60_queda_quien_lo_decidio` | Pasa + pantalla |
| CA-61 | `test_ca61_mi_progreso` y `test_ca61_cada_tecnico_elige_su_meta` | Pasa + pantalla |

## Comprobación a mano de la pantalla

La hizo el Coordinador el 2026-12-14, en Chrome a 1440 px y con bases temporales. CA-58 a CA-61 se miraron después, con un Clerk sustituido y también a 390 px; los demás, antes de añadir el inicio de sesión. Ninguna prueba automática ejecuta el JavaScript de las páginas, así que hay que repetirla si cambian.

| Criterio | Qué se vio |
|---|---|
| CA-07 | El detalle muestra los datos del reclamo, con la sugerencia y la decisión de la persona en paneles separados |
| CA-27 | En Dashboards: Total 10, Pendientes 4, Asignados 3, Atendidos 2, Descartados 1 |
| CA-28 | Hardware 5, Software 2, Garantía 0, Facturación 1, Sin clasificar 2. Los estados y las áreas se prepararon directamente en la base |
| CA-29 | Todos los indicadores y todas las áreas en 0, y "Todavía no hay reclamos" en la lista |
| CA-42 | En la lista, "Simulado" y "Claude". En el detalle, "Sugerencia simulada" con su origen resaltado, y "Sugerencia de la IA" con origen Claude |
| CA-48 | Con `FN-10482`, la laptop dice "Quedan 1 año, 2 meses y 25 días" y el sombrero marca la vuelta 4 de 8; el cargador, "La garantía terminó" |
| CA-49 | El celular comprado el 14 de diciembre de 2025 dice "Hoy es el último día"; el comprado un día antes, "La garantía terminó" |
| CA-58 y CA-59 | El técnico ve "Mis casos" y "Mi progreso". En el detalle no están Ejecutar triage, Asignar ni Descartar, y el área y la urgencia son solo texto |
| CA-60 | El detalle muestra quién hizo el último cambio |
| CA-61 | Con meta 3 y un caso atendido hoy dice "1 de 3" y "Te faltan 2 casos para tu meta"; con meta 1, "Cumpliste tu meta de hoy". Las cifras abren la lista con esa misma cantidad. La supervisora no ve la sección |
| CA-55 | Con los 23 reclamos de ejemplo se pulsó cada barra con reclamos de las seis gráficas con filtro, y las cinco cifras con 7 días. Todas abrieron una lista con esa misma cantidad |

Se comprobó además: campos vacíos y series que no están en la factura; ingresar una factura con dos unidades iguales, con una serie repetida y con todo vacío; buscar facturas, y volver del detalle a la lista con sus filtros. A 390, 820, 1366 y 1440 px ninguna página se desplaza de lado.

## Error conocido

**Con 40 triages a la vez, la app deja de responder** (RN-25). FastAPI ejecuta los endpoints y las tareas en segundo plano en los mismos 40 hilos, y cada triage ocupa uno hasta que termina. Lo demuestra `test_recorrido_caidas`: `test_rn25_crear_responde_aunque_haya_40_triages_en_curso`, marcada con `xfail(strict=True)`: si alguien lo corrige, la suite avisa para quitar la marca; si la app se bloquea con menos de 40, falla. Se aceptó cuando el portal era solo local. Publicado, el límite es el mismo.

## Lo que la suite no cubre

- Cómo clasifica el Claude real (CA-35, a mano), cómo busca el Ollama real (se midió en [`evaluacion_rag.md`](evaluacion_rag.md)) y el flujo importado en un n8n real. El n8n de las pruebas sigue los nodos del archivo exportado, pero no es n8n.
- El Clerk real, el contenedor y la publicación en Railway.
- El comportamiento de la página: inicio de sesión, formularios, avisos y consulta automática.
- Las esperas completas de 10, 40 y 60 segundos. Se comprueba que se piden esos límites y qué pasa cuando se agotan.
