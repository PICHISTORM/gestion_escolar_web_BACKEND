import json
from django.db.models import *
from django.db import transaction
from datetime import date, datetime
from gestion_escolar_api.models import Maestros
from gestion_escolar_api.serializers import UserSerializer
from gestion_escolar_api.serializers import *
from gestion_escolar_api.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from django.contrib.auth.models import Group, User
from django.shortcuts import get_object_or_404


class MaestrosAll(generics.CreateAPIView):
    #Obtener todos los maestros
    # Necesita permisos de autenticación de usuario para poder acceder a la petición
    permission_classes = (permissions.IsAuthenticated,)
    def get(self, request, *args, **kwargs):
        maestros = Maestros.objects.filter(user__is_active=1).order_by("id")
        lista = MaestrosSerializer(maestros, many=True).data
        #se parsean las materias de cada maestro para convertirlas en un array de strings
        for maestro in lista:
            if isinstance(maestro, dict) and "materias_array" in maestro:
                try:
                    maestro["materias_array"] = json.loads(maestro["materias_array"])
                except Exception:
                    maestro["materias_array"] = []
        return Response(lista, 200)

class MaestrosView(generics.CreateAPIView):
    #PERMISOS POR MÉTODO (SOBRESCRIBE EL COMPORTAMIENTO DEFAULT)
    #VERIFICA QUE EL USUARIO ESTÉ AUTENTICADO PARA LAS PETICIONES GET, PUT Y DELETE
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return []  # POST no requiere autenticación
    
    #OBTENER UN MAESTRO ESPECÍFICO POR SU ID
    def get(self, request, *args, **kwargs):
        maestro = Maestros.objects.filter(id=request.GET.get("id"), user__is_active=1).first()
        if not maestro:
            return Response({"message": "Maestro no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        data = MaestrosSerializer(maestro).data

        try:
            data["materias_array"] = json.loads(data["materias_array"])
        except Exception:
            data["materias_array"] = []
        return Response(data, status=status.HTTP_200_OK)


    #Registrar nuevo usuario maestro
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        
        # Serializamos los datos del maestro para volverlo de nuevo JSON
        user = UserSerializer(data=request.data)
        
        if user.is_valid():
            #Grab user data
            role = request.data['rol']
            first_name = request.data['first_name']
            last_name = request.data['last_name']
            email = request.data['email']
            password = request.data['password']

            #Valida si existe el usuario o bien el email registrado
            existing_user = User.objects.filter(email=email).first()

            if existing_user:
                return Response({"message":"Nombre de usuario "+email+", ya existe"},400)

            user = User.objects.create( username = email,
                                        email = email,
                                        first_name = first_name,
                                        last_name = last_name,
                                        is_active = 1)


            user.save()
            #Cifrar la contraseña
            user.set_password(password)
            user.save()

            #Asignar el rol al usuario a la tabla de grupos
            group, created = Group.objects.get_or_create(name=role)
            group.user_set.add(user)
            user.save()

            # Calcula la edad a partir de fecha_nacimiento (YYYY-MM-DD)
            fecha_nacimiento_raw = request.data.get('fecha_nacimiento')
            edad = None
            if fecha_nacimiento_raw:
                try:
                    fecha_nacimiento = datetime.strptime(fecha_nacimiento_raw, "%Y-%m-%d").date()
                    hoy = date.today()
                    edad = hoy.year - fecha_nacimiento.year - ((hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day))
                except ValueError:
                    fecha_nacimiento = None
            else:
                fecha_nacimiento = None

            #Almacenar los datos adicionales del maestro en la tabla de maestros
            maestro = Maestros.objects.create(user=user,
                id_trabajador=request.data['id_trabajador'],
                telefono=request.data['telefono'],
                fecha_nacimiento=fecha_nacimiento,
                rfc=request.data['rfc'],
                cubiculo=request.data['cubiculo'],
                area_investigacion=request.data['area_investigacion'],
                # En el POST, cambiar:
                materias_array = json.dumps(request.data["materias_array"]),                
                edad=edad,
                campus=request.data['campus'],
                sueldo_estimado=request.data['sueldo_estimado']
            )
            
            maestro.save()

            return Response({"Maestro creado ID": maestro.id}, 201)

        return Response(user.errors, status=status.HTTP_400_BAD_REQUEST)
    
    #Funcion para actualizar datos de un maestro por su ID
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        maestro = Maestros.objects.filter(id=request.data["id"], user__is_active=1).first()
        if not maestro:
            return Response({"message": "Maestro no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        # Actualizar datos del maestro
        maestro.id_trabajador = request.data["id_trabajador"]
        maestro.telefono = request.data["telefono"]
        maestro.rfc = request.data["rfc"].upper()
        maestro.cubiculo = request.data["cubiculo"]
        maestro.area_investigacion = request.data["area_investigacion"]
        maestro.materias_array = json.dumps(request.data["materias_array"])
        maestro.campus = request.data["campus"]
        maestro.sueldo_estimado = request.data["sueldo_estimado"]
        # Recalcular edad si se actualiza fecha_nacimiento
        fecha_nacimiento_raw = request.data.get("fecha_nacimiento")
        if fecha_nacimiento_raw:
            try:
                fecha_nacimiento = datetime.strptime(fecha_nacimiento_raw, "%Y-%m-%d").date()
                hoy = date.today()
                maestro.edad = hoy.year - fecha_nacimiento.year - (
                    (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day)
                )
                maestro.fecha_nacimiento = fecha_nacimiento
            except ValueError:
                pass

        maestro.save()

        # Actualizar datos del usuario relacionado
        user = maestro.user
        user.first_name = request.data["first_name"]
        user.last_name = request.data["last_name"]
        user.save()

        return Response({"message": "Maestro actualizado correctamente"}, status=status.HTTP_200_OK)

    #funcion para eliminar un maestro por su ID
    def delete(self, request, *args, **kwargs):
        maestro = get_object_or_404(Maestros, id=request.GET.get("id"))
        try:
            maestro.user.delete()
            return Response({"details":"Maestro eliminado"},200)
        except Exception as e:
            return Response({"details":"Error al eliminar maestro"},400)