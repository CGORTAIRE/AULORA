# Documentacion Tecnica: Modulo Profesor 
 
## 1. Descripcion General 
La clase Profesor hereda de la clase abstracta Persona y modela a los docentes encargados de impartir las asignaturas dentro de AULORA. 
Administra datos personales, especialidad, franjas de disponibilidad y horarios asignados evitando cruces. 
 
## 2. Dependencias del Modulo 
- Persona (.persona): clase base con identificador, cedula, nombre, apellido y el metodo abstracto registrar(). 
- DIAS y FORMATO_HORA (.horario): constantes para validar dias permitidos y formato de hora HH:MM. 
- Horario (.horario): importacion diferida en habilitar_bloque para evitar importaciones circulares. 
 
## 3. Atributos y Propiedades Encapsuladas 
- id_profesor: propiedad de lectura que retorna self.identificador heredado de Persona. 
- especialidad: area academica del docente (valor por defecto: General). 
- horarios_asignados: retorna una copia defensiva de la lista interna de horarios asignados. 
- disponibilidad: retorna una copia defensiva de las tuplas (dia, hora_inicio, hora_fin). 
 
## 4. Validaciones Implementadas 
- Especialidad obligatoria: el setter lanza ValueError si se asigna un valor vacio. 
- Dia valido: comprueba que el dia pertenezca a la coleccion DIAS. 
- Formato de hora: valida cadenas HH:MM usando FORMATO_HORA.fullmatch. 
- Consistencia temporal: exige que la hora de inicio sea estrictamente menor que la hora de fin. 
- Prevencion de solapamientos: bloquea el registro de franjas cruzadas en el mismo dia. 
 
## 5. Metodos Principales 
 
### agregar_disponibilidad(dia, inicio, fin) 
Declara una franja valida en la que el docente puede dictar clases. 
Ignora duplicados exactos y lanza ValueError si existe cruce con otra franja del mismo dia. 
 
### habilitar_bloque(dia, inicio, fin) 
Valida el bloque mediante la clase Horario y fusiona intervalos contiguos o solapados del mismo dia. 
Mantiene la lista de disponibilidad ordenada y sin redundancias. 
 
### consultar_disponibilidad(horario) 
- Retorna False si el docente no tiene franjas declaradas. 
- Comprueba cobertura continua desde hora_inicio hasta hora_fin sin huecos intermedios. 
- Verifica que el horario no se solape con ningun elemento de horarios_asignados. 
 
### agregar_horario(horario) y quitar_horario(horario) 
Registran o liberan franjas asignadas al docente evitando entradas duplicadas. 
 
### registrar(), actualizar(...) y __str__() 
- registrar(): implementacion concreta del metodo abstracto Persona.registrar. 
- actualizar(nombre, apellido, especialidad): actualiza de forma selectiva los campos enviados. 
- __str__(): devuelve la representacion legible Profesor(Nombre Apellido). 
 
## 6. Checklist de Pruebas del Modulo 
- CP-01 [Verificado]: especialidad.setter con cadena vacia lanza ValueError. 
- CP-02 [Verificado]: agregar_disponibilidad con dia fuera de DIAS lanza ValueError. 
- CP-03 [Verificado]: agregar_disponibilidad con hora invalida (ej. 8:00 o 25:00) lanza ValueError. 
- CP-04 [Verificado]: agregar_disponibilidad con inicio igual o posterior a fin lanza ValueError. 
- CP-05 [Verificado]: agregar_disponibilidad detecta cruces en el mismo dia y lanza ValueError. 
- CP-06 [Verificado]: habilitar_bloque unifica correctamente bloques contiguos o solapados. 
- CP-07 [Verificado]: consultar_disponibilidad retorna False cuando el docente no tiene franjas. 
- CP-08 [Verificado]: consultar_disponibilidad retorna True cuando existe cobertura completa sin choques. 
- CP-09 [Verificado]: consultar_disponibilidad retorna False si existe un hueco entre franjas. 
- CP-10 [Verificado]: quitar_horario libera la franja asignada sin afectar las demas. 
 
## 7. Compatibilidad con Persistencia (Pickle) 
La propiedad especialidad usa getattr(self, "_Profesor__especialidad", "General") para mantener compatibilidad con objetos Profesor serializados en archivos pickle antiguos, evitando errores AttributeError al cargar datos previos. 
 
## 8. Integracion con el Resto del Sistema 
- Los servicios de asignacion invocan consultar_disponibilidad antes de vincular un horario. 
- La interfaz grafica consume las propiedades disponibilidad y horarios_asignados en modo de solo lectura gracias a las copias defensivas. 
- Las pruebas unitarias e integracion cubren las restricciones temporales del docente sin alterar el estado interno de otras clases. 
