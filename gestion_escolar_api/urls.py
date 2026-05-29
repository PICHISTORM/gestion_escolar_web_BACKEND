from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from gestion_escolar_api.views import auth
from .views.bootstrap import VersionView
from gestion_escolar_api.views import users, alumnos, maestros

urlpatterns = [
    #Agregamos las endpoints de usuarios
    #Create Admin
        path('admin/', users.AdminView.as_view()),
    #Lista de administradores
        path('lista-admins/', users.AdminAll.as_view()),
    #Edit Admin
       #path('admins-edit/', users.AdminsViewEdit.as_view()),

       #total de usuarios por rol
       path('total-usuarios/', users.TotalUsuarios.as_view()),
    
    #Agregamos las endpoints de alumnos
    #Create Alumno
        path('alumno/', alumnos.AlumnosView.as_view()),
    #Lista de alumnos
        path('lista-alumnos/', alumnos.AlumnosAll.as_view()),

    #Agregamos las endpoints de maestros
    #Create Maestro
        path('maestro/', maestros.MaestrosView.as_view()),
    #Lista de maestros
        path('lista-maestros/', maestros.MaestrosAll.as_view()),

        #login
        path('login/',auth.CustomAuthToken.as_view()),

        #logout
        path('logout/', auth.Logout.as_view()),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
