from django.db.models import *
from gestion_escolar_api.models import *
from gestion_escolar_api.serializers import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
import logging  #para usar los logs 
logger = logging.getLogger(__name__)

class CustomAuthToken(ObtainAuthToken):

    def post(self, request, *args, **kwargs):
        logger.info("Login: entró a CustomAuthToken.post")
        logger.info("Login: datos recibidos=%s", request.data)


        serializer = self.serializer_class(data=request.data,
                                        context={'request': request})

        serializer.is_valid(raise_exception=True)
        logger.info("Login: serializer válido")

        user = serializer.validated_data['user']
        logger.info("Login: usuario autenticado=%s, activo=%s", user.username, user.is_active)
       
        if user.is_active:
            # Obtener perfil y roles del usuario
            roles = user.groups.all()
            role_names = []

            

            # Verifico si el usuario tiene un perfil asociado
            for role in roles:
                role_names.append(role.name)
            #---
            if not role_names:
                logger.warning("Login: usuario sin roles asignados=%s", user.username)
                return Response({"details":"Forbidden"},403)
            #----

            #Si solo es un rol especifico asignamos el elemento 0
            role_names = role_names[0]

            logger.info("Login: rol principal=%s", role_names)
            
            #Esta función genera la clave dinámica (token) para iniciar sesión
            token, created = Token.objects.get_or_create(user=user)
            logger.info("Login: token creado/encontrado=%s", created)
            
            #Verificar que tipo de usuario quiere iniciar sesión
            
            if role_names == 'alumno':
                alumno = Alumnos.objects.filter(user=user).first()

                logger.info("Login: rama alumno, existe=%s", bool(alumno))

                alumno = AlumnosSerializer(alumno).data
                alumno["token"] = token.key
                alumno["rol"] = "alumno"
                return Response(alumno,200)
            if role_names == 'maestro':
                maestro = Maestros.objects.filter(user=user).first()
                
                logger.info("Login: rama maestro, existe=%s", bool(maestro))

                maestro = MaestrosSerializer(maestro).data
                maestro["token"] = token.key
                maestro["rol"] = "maestro"
                return Response(maestro,200)
            if role_names == 'administrador':

                logger.info("Login: rama administrador")

                admin = Administradores.objects.filter(user=user).first()
                logger.info("Login: administrador asociado existe=%s", bool(admin))

                if not admin:
                    return Response({"details": "Forbidden"}, 403)

                admin_data = AdminSerializer(admin).data
                admin_data['token'] = token.key
                admin_data["rol"] = "administrador"
                return Response(admin_data,200)
            else:
                logger.warning("Login: rol no reconocido=%s", role_names)
                return Response({"details":"Forbidden"},403)
                pass

        logger.warning("Login: usuario inactivo")
        return Response({}, status=status.HTTP_403_FORBIDDEN)



class Logout(generics.GenericAPIView):

    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        logger.info("Logout: entró a Logout.get")
        logger.info("Logout: usuario=%s", request.user)

        
        user = request.user
        print(str(user))
        if user.is_active:
            
            token = Token.objects.get(user=user)
            token.delete()
            logger.info("Logout: token eliminado para usuario=%s", request.user)

            return Response({'logout':True})

        logger.info("Logout: usuario inactivo=%s", request.user)
        return Response({'logout': False})