# UniMi Task Manager

Sistema de gestión de tareas desarrollado con Django para fines académicos.

## Funcionalidades

- Registro e inicio de sesión de usuarios
- Creación, edición y eliminación de tareas
- Asignación de tareas a usuarios específicos
- Filtrado y búsqueda de tareas
- Visualización de tareas completadas y pendientes
- Gestión de perfiles de usuario

## Requisitos

- Python 3.12+
- Django 5.x

## Instalación

```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual (Windows)
venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Aplicar migraciones
python manage.py migrate

# Crear superusuario
python manage.py createsuperuser

# Ejecutar servidor
python manage.py runserver
```

## Ejecutar Tests

```bash
python manage.py test
```

## Estructura del Proyecto

- `config/` — Configuración del proyecto Django
- `accounts/` — App de autenticación y perfiles de usuario
- `tasks/` — App de gestión de tareas
- `templates/` — Templates HTML
- `static/` — Archivos estáticos (CSS)
