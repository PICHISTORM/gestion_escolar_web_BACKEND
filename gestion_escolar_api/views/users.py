from django.db.models import *
from django.db import transaction
from gestion_escolar_api.models import Administradores, Maestros
from gestion_escolar_api.serializers import UserSerializer
from gestion_escolar_api.serializers import *
from gestion_escolar_api.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from django.contrib.auth.models import Group

class AdminAll(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    #invocamos la peticion GET para obtener la lista de administradores
    def get(self, request, *args, **kwargs):
        admins = Administradores.objects.filter(user__is_active=1).order_by("id")
        if not admins:
            return Response({"message": "Administrador no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AdminSerializer(admins, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    


    
class AdminView(generics.CreateAPIView):
    # Permisos por método (sobrescribe el comportamiento default)
    # Verifica que el usuario esté autenticado para las peticiones GET, PUT y DELETE
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return []  # POST no requiere autenticación
    
    #obtener un administrador especifico por su ID
    def get(self, request, *args, **kwargs):
        
        admin = Administradores.objects.filter(id=request.GET.get("id"), user__is_active=1).first()  # Filtrar por ID y verificar que el usuario esté activo
        if not admin:
            return Response({"message": "Administrador no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AdminSerializer(admin)
        return Response(serializer.data, status=status.HTTP_200_OK)


    
    #Registrar nuevo usuario administrador
    @transaction.atomic
    def post(self, request, *args, **kwargs):
        
        # Serializamos los datos del administrador para volverlo de nuevo JSON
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

            #Almacenar los datos adicionales del administrador en la tabla de administradores
            admin = Administradores.objects.create(user=user,
                                            clave_admin= request.data["clave_admin"],
                                            telefono= request.data["telefono"],
                                            rfc= request.data["rfc"].upper(),
                                            edad= request.data["edad"],
                                            ocupacion= request.data["ocupacion"],
                                            modalidad= request.data["modalidad"],
                                            grado_academico= request.data["grado_academico"])
            
            admin.save()

            return Response({"Administrador creado ID": admin.id }, 201)

        return Response(user.errors, status=status.HTTP_400_BAD_REQUEST)


    #Funcion para actualizar datos de un administrador por su ID
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        admin = Administradores.objects.filter(id=request.data["id"], user__is_active=1).first()  # Filtrar por ID y verificar que el usuario esté activo
        if not admin:
            return Response({"message": "Administrador no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        
        # Actualizar los datos del administrador
        admin.clave_admin = request.data["clave_admin"]
        admin.telefono = request.data["telefono"]
        admin.rfc = request.data["rfc"].upper()
        admin.edad = request.data["edad"]
        admin.ocupacion = request.data["ocupacion"]
        admin.modalidad = request.data["modalidad"]
        admin.grado_academico = request.data["grado_academico"]
        admin.save()

        # Actualizar los datos del usuario relacionado
        user = admin.user
        user.first_name = request.data["first_name"]
        user.last_name = request.data["last_name"]
        #guardamos los cambios del usuario no es necesario actualizar la contraseña
        user.save()

        return Response({"message": "Administrador actualizado correctamente"}, status=status.HTTP_200_OK)
    

    #Función para eliminar un administrador específico por su ID
    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        admin = Administradores.objects.filter(id=request.GET.get("id"), user__is_active=1).first()
        if not admin:
            return Response({"message": "Administrador no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            admin.user.delete()
            return Response({"details":"Administrador eliminado"},200)
        except Exception as e:
            return Response({"details":"Error al eliminar administrador"},400)
        
    #Función para desactivar un administrador específico por su ID
    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        admin = Administradores.objects.filter(id=request.data["id"], user__is_active=1).first()
        if not admin:
            return Response({"message": "Administrador no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            admin.user.is_active = False
            admin.user.save()
            return Response({"details":"Administrador desactivado"},200)
        except Exception as e:
            return Response({"details":"Error al desactivar administrador"},400)



class TotalUsuarios(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        total_admins = Administradores.objects.filter(user__is_active=1).count()
        total_maestros = Maestros.objects.filter(user__is_active=1).count()
        total_alumnos = Alumnos.objects.filter(user__is_active=1).count()

        #En caso de error al obtener los totales, se devuelve un mensaje de error
        try:
           
            return Response({
                "total_admins": total_admins,
                "total_maestros": total_maestros,
                "total_alumnos": total_alumnos
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
             return Response({"message": "Error al obtener el total de usuarios"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
