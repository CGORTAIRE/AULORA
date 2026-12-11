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
- Pendiente: CP-01 validar rechazo de especialidad vacia. 
- Pendiente: CP-02 validar rechazo de dia fuera de DIAS. 
- Pendiente: CP-03 validar formato de hora HH:MM invalido. 
- Pendiente: CP-04 validar error cuando inicio es mayor o igual a fin. 
- Pendiente: CP-05 validar deteccion de franjas cruzadas en el mismo dia. 
- Pendiente: CP-06 validar union de bloques contiguos en habilitar_bloque. 
- Pendiente: CP-07 validar retorno False sin disponibilidad declarada. 
- Pendiente: CP-08 validar cobertura continua en consultar_disponibilidad. 
- Pendiente: CP-09 validar rechazo ante huecos entre franjas. 
- Pendiente: CP-10 validar liberacion de franja en quitar_horario. 
