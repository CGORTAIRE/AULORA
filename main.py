from modelos import Carrera, Materia, Profesor, Aula, Estudiante, Horario
from servicios import ServicioAsignacionHorarios

def main():
    carrera=Carrera(1,"TI","Tecnologías de la Información","Ciencias de la Vida y Tecnologías")
    poo=Materia(1,"POO","Programación Orientada a Objetos",4,3)
    bd=Materia(2,"BD","Base de Datos",4,3)
    carrera.agregar_materia(poo); carrera.agregar_materia(bd)
    profesor=Profesor(1,"1300000001","Jharol","Ormaza")
    poo.asignar_profesor(profesor); bd.asignar_profesor(profesor)
    aula1=Aula(1,"A-101","Aula 101",35,"Teoría"); aula2=Aula(2,"A-102","Aula 102",35,"Teoría")
    estudiante=Estudiante(1,"1300000002","Carlos","Gortaire",3)
    for obj in (carrera,poo,bd,profesor,aula1,estudiante): obj.registrar()
    servicio=ServicioAsignacionHorarios()
    h1=Horario(1,"Lunes","08:00","10:00"); h2=Horario(2,"Lunes","09:00","11:00"); h3=Horario(3,"Martes","08:00","10:00")
    print("\n--- Asignación de horarios ---")
    print("h1:",servicio.asignar(h1,poo,profesor,aula1))
    print("h2:",servicio.asignar(h2,bd,profesor,aula2),"<- conflicto de profesor")
    print("h3:",servicio.asignar(h3,bd,profesor,aula1))
    print("\n--- Matrícula del estudiante ---")
    print("Asignar POO:",estudiante.asignar_materia(poo)); print("Asignar BD:",estudiante.asignar_materia(bd))
    print("\n--- Horario del estudiante ---")
    for h in estudiante.consultar_horario(): print(h)
    print("\nCapacidad:",aula1.capacidad)
    try: print(aula1.__capacidad)
    except AttributeError: print("aula1.__capacidad -> AttributeError (atributo privado)")

if __name__ == "__main__": main()
