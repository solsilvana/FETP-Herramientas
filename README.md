<h1 align="center">Laboratorio de IA en Salud</h1>

<p align="center">
  <strong>Silvana + Compis</strong> · Vigilancia epidemiológica en Colombia<br>
  Curso práctico de 10 horas · Windows · Python 3.11 o superior
</p>

<p align="center">
  <img src="assets/img/equipo_compis.png" width="510" alt="El equipo de Silvana y Compis analiza gráficas, calendarios y redes de contactos">
</p>

<p align="center">
  <a href="#inicio">Inicio</a> ·
  <a href="#ejercicios">Ejercicios</a> ·
  <a href="#ruta-del-curso">Ruta del curso</a> ·
  <a href="#soporte">Soporte</a> ·
  <a href="assets/docs/Manual_tableros_interactivos.html">Manual</a>
</p>

¿Cómo pueden ser correctos dos totales distintos de tosferina para el mismo año? En este laboratorio vas a cambiar el corte de un tablero, reconstruir el canal endémico de dengue y verificar los resultados antes de presentarlos.

Inicio

Necesitas Python con el lanzador py y un navegador actualizado. Los ejemplos se procesan en tu equipo, sin cuenta ni clave de IA. Solo necesitas internet para instalar las dependencias.

Si recibiste un ZIP, extrae todo su contenido y abre la carpeta 03_Laboratorio.

Haz doble clic en INICIAR_LABORATORIO.bat. Si falta el entorno de Python, el iniciador ejecutará INSTALAR.bat automáticamente.

Espera a que aparezca TABLERO LISTO. Si el navegador no se abre, copia la dirección que aparece junto a ese mensaje.

Mantén la consola abierta mientras trabajas. Cuando termines, guarda tus resultados y pulsa Ctrl + C en la consola.

Versión 4 · El puerto puede cambiar en cada sesión. Usa la dirección de la consola, incluso si el manual docente de la versión 3 indica un puerto fijo. Si tienes el paquete completo, también puedes iniciar desde ABRIR_TABLEROS_V4.bat.

Ejercicios

Los datos de práctica ya están cargados. Puedes comenzar sin importar ningún archivo.

Dengue · ¿Cuántos registros se esperaban?

En 2.1 Dengue, selecciona Colombia y 2025. Conserva los años históricos 2019–2024 y pulsa Calcular y mostrar. En Observados y esperados, abre Ver cada componente del cálculo y busca la semana epidemiológica (SE) 12.

Registros observados (O)

Registros esperados (E)

Razón O/E

2.569

2.352

1,09

Para calcular el esperado, el tablero promedia 18 valores de las semanas 11, 12 y 13 de los seis años históricos. El recuento supera en un 9,2 % el valor esperado. Verifícalo con Descargar cálculo O/E.

Tosferina · ¿Qué cambia al incluir una semana más?

En 2.2 Tosferina, selecciona 2025, pulsa Colombia completa y fija el corte en la SE 52. Pulsa Actualizar seguimiento. Cambia solo el corte a la SE 53 y vuelve a actualizar.

<details>
<summary><strong>Ver el resultado y probar con Medellín</strong></summary>

El acumulado de Colombia pasa de 1.167 a 1.193 casos confirmados. Ambos totales son correctos para sus respectivos cortes. La semana 53 aporta 26 registros.

Vuelve a la SE 52, elige Antioquia → Medellín y pulsa Actualizar seguimiento. Debes ver 129 confirmados. Usa Descargar PowerPoint editable y comprueba que el territorio, el corte y la cifra coincidan con el tablero.

</details>

Antes de cerrar · Si cargaste datos propios de tosferina, pulsa Guardar proyecto agregado. Al recargar la página vuelve el ejemplo. Recupera tus datos con Abrir proyecto agregado y selecciona de nuevo los filtros.

Ruta del curso

Módulo

Qué vas a practicar

01 · Lógica de programación

Ejecutar una regla paso a paso y comprobar qué ocurre si falta una fecha.

2.1 · Dengue

Construir un canal endémico, revisar la razón O/E y descargar la tabla o el gráfico SVG.

2.2 · Tosferina

Comparar casos e incidencia municipal, explorar el mapa y exportar una diapositiva editable.

03 · Historias en el tiempo

Ordenar los hitos de un caso ficticio de sarampión en una línea de tiempo.

04 · Red de contactos

Revisar qué vínculos son compatibles con las fechas de las historias.

05 · Informes con un corte

Preparar un informe periódico de dengue o un informe de brote a las 24 o 72 horas en Word.

06 · Modelos y decisiones

Comparar pronósticos con datos sintéticos y cambiar los supuestos de un simulador SIR.

07 · Pipeline y código

Identificar las entradas, las reglas y las pruebas necesarias para reproducir un resultado.

<details>
<summary><strong>Para practicar con IA · ¿Cómo revisarías el cálculo de dengue?</strong></summary>

Prueba esta instrucción y compara la respuesta con la tabla que descargaste.

En la semana 12 observé 2.569 registros de dengue. El promedio histórico es de 2.352. Calcula la razón observado/esperado y el porcentaje de diferencia. Muéstrame las operaciones sin redondear los valores intermedios. ¿Qué información adicional necesitarías para interpretar el resultado?

</details>

Cómo leer los datos

Dengue (2016–2025) utiliza registros de notificación del evento 210 por territorio de ocurrencia. Una misma persona puede tener más de un registro.

Tosferina (2019–2025) utiliza casos confirmados del evento 800 y población municipal del DANE del mismo año. En el mapa, el blanco indica cero registros y el gris indica que la tasa no se pudo calcular.

Sarampión y brotes utilizan personajes y situaciones ficticias.

Uso docente y confidencialidad · Los ejercicios no constituyen reportes oficiales. Una señal estadística por sí sola no confirma un brote. Evita enviar datos personales a herramientas de IA. Antes de compartir resultados, aplica los criterios de confidencialidad de tu institución, incluso a los recuentos municipales pequeños.

Soporte

Si ocurre esto

Qué hacer

La instalación se interrumpe

Comprueba la versión con py -3 --version, revisa la conexión y ejecuta INSTALAR.bat.

El navegador muestra una sesión anterior o falla la exportación

Abre la dirección de TABLERO LISTO. La exportación a PowerPoint requiere que el servidor local esté activo.

El laboratorio no se abre

En el paquete completo, ejecuta COMPROBAR_V4.bat. El resultado esperado es PRUEBA OK. Si falla, revisa logs/arranque_v4.txt.

<details>
<summary><strong>Pruebas desde PowerShell</strong></summary>

Desde 03_Laboratorio, comprueba el inicio, la exportación a PowerPoint y las funciones de Python.

.\INICIAR_LABORATORIO.bat --self-test
.\.venv\Scripts\python.exe -m unittest discover -s tests

Si tienes Node.js, también puedes comprobar los cálculos de ambos tableros.

node tests/test_dengue_oe.cjs
node tests/test_tosferina_engine.cjs

</details>

<details>
<summary><strong>Reconstrucción de los agregados y del mapa de tosferina</strong></summary>

Trabaja en una copia del laboratorio. Este proceso reemplaza los agregados de ejemplo y el mapa municipal. Para explorar los tableros puedes omitirlo.

Ajusta la ruta de origen y ejecuta el comando desde la copia de 03_Laboratorio. El script busca los Excel en DatosTosferina/Casos y DatosTosferina/Poblacion, y el mapa en Mapa/Mapa/COL_ADM2_GML.gml.

.\.venv\Scripts\python.exe PREPARAR_DATOS.py --source "D:\Datos\TableroTosferina"

</details>

Material para la clase

Guía de uso y metodología · Abre el manual de los tableros en tu navegador.

Presentación y prompt · El paquete completo incluye ocho diapositivas en 01_Presentaciones y el prompt de los seis pasos en 02_Manuales.

<p align="center">
  <strong>Construimos juntos. Verificamos siempre.</strong><br>
  Silvana Zapata Bedoya + Compis · @solsilvanazb_episig
</p>
