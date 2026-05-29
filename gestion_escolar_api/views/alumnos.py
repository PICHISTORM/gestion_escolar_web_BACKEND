from django.db.models import *
from django.db import transaction
from gestion_escolar_api.models import Alumnos
from gestion_escolar_api.serializers import UserSerializer
from gestion_escolar_api.serializers import *
from gestion_escolar_api.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from django.contrib.auth.models import Group, User
import json
from django.shortcuts import get_object_or_404

class AlumnosAll(generics.CreateAPIView):
    # Obtener todos los alumnos activos
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        alumnos = Alumnos.objects.filter(user__is_active=1).order_by("id")
        lista = AlumnosSerializer(alumnos, many=True).data

        # Parsear materias_array de string JSON a arreglo
        for alumno in lista:
            if isinstance(alumno, dict) and "materias_array" in alumno:
                try:
                    alumno["materias_array"] = json.loads(alumno["materias_array"])
                except Exception:
                    alumno["materias_array"] = []

        return Response(lista, 200)

class AlumnosView(generics.CreateAPIView):
    # Permisos por método (sobrescribe el comportamiento default)
    # Verifica que el usuario esté autenticado para las peticiones GET, PUT y DELETE
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return []  # POST no requiere autenticación
    

    def get(self, request, *args, **kwargs):
        alumno = Alumnos.objects.filter(id=request.GET.get("id"), user__is_active=1).first()
        if not alumno:
            return Response({"message": "Alumno no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AlumnosSerializer(alumno).data

        try:
            serializer["materias_array"] = json.loads(serializer["materias_array"])
        except Exception:
            serializer["materias_array"] = []
        return Response(serializer, status=status.HTTP_200_OK)

    # Registrar nuevo usuario alumno
    @transaction.atomic
    def post(self, request, *args, **kwargs):

        # Serializamos los datos del alumno para volverlo de nuevo JSON
        user = UserSerializer(data=request.data)

        if user.is_valid():
            # Grab user data
            role = request.data['rol']
            first_name = request.data['first_name']
            last_name = request.data['last_name']
            email = request.data['email']
            password = request.data['password']

            # Valida si existe el usuario o bien el email registrado
            existing_user = User.objects.filter(email=email).first()

            if existing_user:
                return Response({"message": "Nombre de usuario " + email + ", ya existe"}, 400)

            user = User.objects.create(username=email,
                                       email=email,
                                       first_name=first_name,
                                       last_name=last_name,
                                       is_active=1)

            user.save()
            # Cifrar la contraseña
            user.set_password(password)
            user.save()

            # Asignar el rol al usuario a la tabla de grupos
            group, created = Group.objects.get_or_create(name=role)
            group.user_set.add(user)
            user.save()

            # Almacenar los datos adicionales del alumno en la tabla de alumnos
            alumno = Alumnos.objects.create(
                user=user,
                id_matricula=request.data["id_matricula"],
                fecha_nacimiento=request.data["fecha_nacimiento"],
                carrera=request.data["carrera"],
                materias_array = json.dumps(request.data["materias_array"]),
                sexo = request.data["sexo"],
                direccion = request.data["direccion"]
            )
            alumno.save()

            return Response({"Alumno creado ID": alumno.id}, 201)

        return Response(user.errors, status=status.HTTP_400_BAD_REQUEST)
    
   
    
    #Funcion para actualizar datos de un alumno por su ID
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        alumno = Alumnos.objects.filter(id=request.data["id"], user__is_active=1).first()
        if not alumno:
            return Response({"message": "Alumno no encontrado"}, status=status.HTTP_404_NOT_FOUND)  

        # Actualizar datos del alumno
        alumno.id_matricula = request.data["id_matricula"]
        alumno.fecha_nacimiento = request.data["fecha_nacimiento"]
        alumno.carrera = request.data["carrera"]
        alumno.materias_array = json.dumps(request.data["materias_array"])
        alumno.sexo = request.data["sexo"]
        alumno.direccion = request.data["direccion"]
        alumno.save()

        # Actualizar datos del usuario relacionado
        user = alumno.user
        user.first_name = request.data["first_name"]
        user.last_name = request.data["last_name"]
        user.save()

        return Response({"message": "Alumno actualizado correctamente"}, status=status.HTTP_200_OK)


    #Funcion para eliminar un alumno por su ID
    def delete(self, request, *args, **kwargs):
        alumno = get_object_or_404(Alumnos, id=request.GET.get("id"))
        try:
            alumno.user.delete()
            return Response({"details":"Alumno eliminado"},200)
        except Exception as e:
            return Response({"details":"Error al eliminar alumno"},400)
