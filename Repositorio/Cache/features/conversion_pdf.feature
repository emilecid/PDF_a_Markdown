Feature: Conversion de PDF digital a Markdown limpio

  @s1
  Scenario: Convertir un PDF digital desde CLI y generar Markdown con reporte
    Given existe un PDF digital de entrada
    When ejecuto el conversor indicando ruta de entrada y carpeta de salida
    Then se crea un archivo Markdown no vacio
    And se crea un reporte de revision con metricas de limpieza
    And se actualizan los informes YAML de Informes
