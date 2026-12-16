# Laboratorio IA en Salud · Silvana + Compis

Ejecuta INSTALAR.bat una vez e INICIAR_LABORATORIO.bat para usarlo. Servidor local: http://127.0.0.1:8058.

Versión 3: 2.1 Dengue interactivo + O/E; 2.2 Tosferina municipal, anomalías y exportación PowerPoint.

Manual completo: assets/docs/Manual_tableros_interactivos.html. Prompt y ocho diapositivas en las carpetas hermanas 02_Manuales y 01_Presentaciones.

Pruebas: `python -m unittest discover -s tests` y, con Node opcional, `node tests/test_tosferina_engine.cjs`.

Reconstrucción: `python PREPARAR_DATOS.py --source "D:\Conferencias\AI Salud\TableroTosferina"`. Trabaja sobre una copia: reemplaza los agregados del ejemplo.

No publicar bases ni agregados pequeños sin aplicar los criterios institucionales de confidencialidad.
