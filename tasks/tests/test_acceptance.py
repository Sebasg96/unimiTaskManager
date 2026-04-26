"""
Pruebas de aceptación del sistema UniMi Task Manager.

Verifican que el sistema cumple con los requisitos funcionales especificados,
simulando flujos completos de usuario de extremo a extremo.

Funcionalidades cubiertas:
  1. Registro e inicio de sesión de usuarios
  2. Creación, edición y eliminación de tareas
  3. Asignación de tareas a usuarios específicos
  4. Filtrado y búsqueda de tareas
  5. Visualización de tareas completadas y pendientes
  6. Gestión de perfiles de usuario
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from tasks.models import Task


# ---------------------------------------------------------------------------
# RF-01: Registro e inicio de sesión de usuarios
# ---------------------------------------------------------------------------

class AcceptanceRegistroLoginTest(TestCase):
    """
    REQUISITO: El sistema permite registrar nuevos usuarios e iniciar sesión.
    """

    def setUp(self):
        self.client = Client()

    def test_flujo_registro_completo(self):
        """
        ESCENARIO: Un visitante se registra y queda autenticado en el sistema.

        Dado que el visitante accede a la página de registro,
        cuando completa el formulario con datos válidos,
        entonces se crea su cuenta, se genera su perfil y es redirigido al dashboard.
        """
        response = self.client.post(reverse('register'), {
            'username': 'estudiante01',
            'email': 'estudiante01@unimi.edu',
            'password1': 'ClaveSegura123!',
            'password2': 'ClaveSegura123!',
        })
        # Redirige al dashboard tras registro exitoso
        self.assertRedirects(response, reverse('home'))
        # El usuario existe en la base de datos
        self.assertTrue(User.objects.filter(username='estudiante01').exists())
        # El perfil extendido fue creado automáticamente
        user = User.objects.get(username='estudiante01')
        self.assertTrue(hasattr(user, 'profile'))
        # El usuario está autenticado
        dashboard = self.client.get(reverse('home'))
        self.assertTrue(dashboard.wsgi_request.user.is_authenticated)

    def test_flujo_login_y_logout(self):
        """
        ESCENARIO: Un usuario registrado inicia y cierra sesión.

        Dado que existe una cuenta registrada,
        cuando el usuario introduce sus credenciales correctas,
        entonces accede al sistema; al hacer logout queda desautenticado.
        """
        User.objects.create_user(username='usuario01', email='u@u.com', password='Pass1234!')
        # Login exitoso
        response = self.client.post(reverse('login'), {
            'username': 'usuario01',
            'password': 'Pass1234!',
        })
        self.assertRedirects(response, reverse('home'))
        # Logout
        self.client.post(reverse('logout'))
        response = self.client.get(reverse('home'))
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_acceso_denegado_sin_autenticacion(self):
        """
        ESCENARIO: Las páginas protegidas redirigen al login si no hay sesión.

        Dado que no hay sesión activa,
        cuando se intenta acceder al dashboard o a la lista de tareas,
        entonces el sistema redirige a la página de login.
        """
        urls_protegidas = [
            reverse('home'),
            reverse('task_list'),
            reverse('task_create'),
            reverse('profile'),
        ]
        for url in urls_protegidas:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302,
                             msg=f"{url} debería redirigir si no hay sesión")
            self.assertIn('/login', response['Location'])

    def test_registro_rechaza_email_duplicado(self):
        """
        ESCENARIO: El sistema impide registrar dos cuentas con el mismo email.

        Dado que ya existe un usuario con un email,
        cuando otro visitante intenta registrarse con ese mismo email,
        entonces el sistema muestra un error y no crea la cuenta.
        """
        User.objects.create_user(username='primero', email='dup@unimi.edu', password='pass')
        response = self.client.post(reverse('register'), {
            'username': 'segundo',
            'email': 'dup@unimi.edu',
            'password1': 'ClaveSegura123!',
            'password2': 'ClaveSegura123!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='segundo').exists())


# ---------------------------------------------------------------------------
# RF-02: Creación, edición y eliminación de tareas
# ---------------------------------------------------------------------------

class AcceptanceCRUDTareasTest(TestCase):
    """
    REQUISITO: El sistema permite crear, editar y eliminar tareas.
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='gestor', email='gestor@unimi.edu', password='Pass1234!',
        )
        self.client.login(username='gestor', password='Pass1234!')

    def test_flujo_crear_tarea(self):
        """
        ESCENARIO: Un usuario crea una nueva tarea con todos sus campos.

        Dado que el usuario está autenticado y accede al formulario de creación,
        cuando completa el título, estado y prioridad y envía el formulario,
        entonces la tarea se guarda y el usuario es enviado a la lista de tareas.
        """
        response = self.client.post(reverse('task_create'), {
            'title': 'Preparar informe mensual',
            'description': 'Consolidar datos del mes de abril',
            'status': Task.Status.PENDING,
            'priority': Task.Priority.HIGH,
            'assigned_to': '',
            'due_date': '2030-04-30',
        })
        self.assertRedirects(response, reverse('task_list'))
        task = Task.objects.get(title='Preparar informe mensual')
        self.assertEqual(task.created_by, self.user)
        self.assertEqual(task.priority, Task.Priority.HIGH)
        self.assertEqual(str(task.due_date), '2030-04-30')

    def test_flujo_editar_tarea(self):
        """
        ESCENARIO: Un usuario edita una tarea existente para cambiar su estado.

        Dado que existe una tarea pendiente,
        cuando el usuario la edita y cambia el estado a 'en progreso',
        entonces el cambio se refleja en la base de datos.
        """
        task = Task.objects.create(
            title='Revisar código', created_by=self.user, status=Task.Status.PENDING,
        )
        response = self.client.post(reverse('task_update', kwargs={'pk': task.pk}), {
            'title': 'Revisar código',
            'description': '',
            'status': Task.Status.IN_PROGRESS,
            'priority': Task.Priority.MEDIUM,
            'assigned_to': '',
            'due_date': '',
        })
        self.assertRedirects(response, reverse('task_list'))
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.IN_PROGRESS)

    def test_flujo_eliminar_tarea(self):
        """
        ESCENARIO: Un usuario elimina una tarea tras confirmar la acción.

        Dado que existe una tarea,
        cuando el usuario confirma su eliminación en la página de confirmación,
        entonces la tarea deja de existir en el sistema.
        """
        task = Task.objects.create(title='Tarea obsoleta', created_by=self.user)
        task_id = task.id
        # Verifica la página de confirmación
        confirm_response = self.client.get(reverse('task_delete', kwargs={'pk': task_id}))
        self.assertEqual(confirm_response.status_code, 200)
        # Confirma la eliminación
        response = self.client.post(reverse('task_delete', kwargs={'pk': task_id}))
        self.assertRedirects(response, reverse('task_list'))
        self.assertFalse(Task.objects.filter(id=task_id).exists())

    def test_tarea_creada_aparece_en_lista(self):
        """
        ESCENARIO: Una tarea recién creada es visible en la lista de tareas.

        Dado que el usuario crea una tarea,
        cuando navega a la lista de tareas,
        entonces ve la tarea en la lista.
        """
        Task.objects.create(title='Tarea visible', created_by=self.user)
        response = self.client.get(reverse('task_list'))
        self.assertContains(response, 'Tarea visible')

    def test_tarea_eliminada_no_aparece_en_lista(self):
        """
        ESCENARIO: Una tarea eliminada desaparece de la lista.

        Dado que el usuario elimina una tarea,
        cuando navega a la lista de tareas,
        entonces la tarea ya no aparece.
        """
        task = Task.objects.create(title='Tarea por eliminar', created_by=self.user)
        self.client.post(reverse('task_delete', kwargs={'pk': task.pk}))
        response = self.client.get(reverse('task_list'))
        self.assertNotContains(response, 'Tarea por eliminar')


# ---------------------------------------------------------------------------
# RF-03: Asignación de tareas a usuarios específicos
# ---------------------------------------------------------------------------

class AcceptanceAsignacionTareasTest(TestCase):
    """
    REQUISITO: El sistema permite asignar tareas a usuarios específicos.
    """

    def setUp(self):
        self.client = Client()
        self.creador = User.objects.create_user(
            username='creador', email='creador@unimi.edu', password='Pass1234!',
        )
        self.asignado = User.objects.create_user(
            username='asignado', email='asignado@unimi.edu', password='Pass1234!',
        )
        self.client.login(username='creador', password='Pass1234!')

    def test_crear_tarea_asignada_a_otro_usuario(self):
        """
        ESCENARIO: Un usuario crea una tarea y la asigna a un compañero.

        Dado que existen dos usuarios registrados,
        cuando el creador crea una tarea seleccionando al compañero en assigned_to,
        entonces la tarea queda asignada a ese usuario.
        """
        response = self.client.post(reverse('task_create'), {
            'title': 'Tarea para el compañero',
            'description': 'Por favor revisar antes del viernes',
            'status': Task.Status.PENDING,
            'priority': Task.Priority.MEDIUM,
            'assigned_to': self.asignado.pk,
            'due_date': '',
        })
        self.assertRedirects(response, reverse('task_list'))
        task = Task.objects.get(title='Tarea para el compañero')
        self.assertEqual(task.assigned_to, self.asignado)

    def test_usuario_asignado_ve_la_tarea_en_su_lista(self):
        """
        ESCENARIO: El usuario asignado puede ver la tarea en su lista.

        Dado que una tarea ha sido asignada a un usuario,
        cuando ese usuario accede a su lista de tareas,
        entonces la tarea aparece en su lista aunque no la haya creado.
        """
        Task.objects.create(
            title='Tarea asignada al compañero',
            created_by=self.creador,
            assigned_to=self.asignado,
        )
        self.client.login(username='asignado', password='Pass1234!')
        response = self.client.get(reverse('task_list'))
        self.assertContains(response, 'Tarea asignada al compañero')

    def test_tarea_sin_asignar_no_visible_para_terceros(self):
        """
        ESCENARIO: Una tarea sin asignar no es visible para usuarios no relacionados.

        Dado que una tarea es creada por usuario A sin asignarla,
        cuando el usuario B accede a su lista,
        entonces no ve la tarea de A.
        """
        Task.objects.create(title='Tarea privada de creador', created_by=self.creador)
        self.client.login(username='asignado', password='Pass1234!')
        response = self.client.get(reverse('task_list'))
        self.assertNotContains(response, 'Tarea privada de creador')

    def test_reasignar_tarea_a_otro_usuario(self):
        """
        ESCENARIO: Una tarea puede ser reasignada a otro usuario mediante edición.

        Dado que una tarea está asignada a un usuario,
        cuando el creador la edita y cambia el assigned_to,
        entonces la tarea queda asignada al nuevo usuario.
        """
        task = Task.objects.create(
            title='Tarea reasignable',
            created_by=self.creador,
            assigned_to=self.asignado,
            status=Task.Status.PENDING,
            priority=Task.Priority.MEDIUM,
        )
        nuevo_usuario = User.objects.create_user(username='nuevo', password='pass')
        self.client.post(reverse('task_update', kwargs={'pk': task.pk}), {
            'title': 'Tarea reasignable',
            'description': '',
            'status': Task.Status.PENDING,
            'priority': Task.Priority.MEDIUM,
            'assigned_to': nuevo_usuario.pk,
            'due_date': '',
        })
        task.refresh_from_db()
        self.assertEqual(task.assigned_to, nuevo_usuario)


# ---------------------------------------------------------------------------
# RF-04: Filtrado y búsqueda de tareas
# ---------------------------------------------------------------------------

class AcceptanceFiltradoTareasTest(TestCase):
    """
    REQUISITO: El sistema permite filtrar y buscar tareas por múltiples criterios.
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='tester', email='tester@unimi.edu', password='Pass1234!',
        )
        self.client.login(username='tester', password='Pass1234!')
        # Datos de prueba variados
        Task.objects.create(
            title='Auditoría de seguridad',
            description='Revisar vulnerabilidades del sistema',
            status=Task.Status.PENDING,
            priority=Task.Priority.HIGH,
            created_by=self.user,
        )
        Task.objects.create(
            title='Actualizar dependencias',
            status=Task.Status.IN_PROGRESS,
            priority=Task.Priority.MEDIUM,
            created_by=self.user,
        )
        Task.objects.create(
            title='Documentar API',
            status=Task.Status.COMPLETED,
            priority=Task.Priority.LOW,
            created_by=self.user,
        )

    def test_busqueda_por_palabra_clave(self):
        """
        ESCENARIO: El usuario busca tareas por una palabra clave.

        Dado que existen varias tareas,
        cuando el usuario busca 'seguridad',
        entonces solo ve la tarea que contiene esa palabra en título o descripción.
        """
        response = self.client.get(reverse('task_list'), {'search': 'seguridad'})
        self.assertContains(response, 'Auditoría de seguridad')
        self.assertNotContains(response, 'Actualizar dependencias')
        self.assertNotContains(response, 'Documentar API')

    def test_filtro_por_estado_pendiente(self):
        """
        ESCENARIO: El usuario filtra para ver solo las tareas pendientes.

        Dado que existen tareas en distintos estados,
        cuando selecciona el filtro 'Pendiente',
        entonces solo ve las tareas en ese estado.
        """
        response = self.client.get(reverse('task_list'), {'status': 'pending'})
        self.assertContains(response, 'Auditoría de seguridad')
        self.assertNotContains(response, 'Actualizar dependencias')
        self.assertNotContains(response, 'Documentar API')

    def test_filtro_por_prioridad_alta(self):
        """
        ESCENARIO: El usuario filtra para ver solo las tareas de alta prioridad.

        Dado que existen tareas con distintas prioridades,
        cuando selecciona el filtro 'Alta',
        entonces solo ve las tareas de alta prioridad.
        """
        response = self.client.get(reverse('task_list'), {'priority': 'high'})
        self.assertContains(response, 'Auditoría de seguridad')
        self.assertNotContains(response, 'Actualizar dependencias')
        self.assertNotContains(response, 'Documentar API')

    def test_filtros_combinados(self):
        """
        ESCENARIO: El usuario combina búsqueda por texto y filtro por estado.

        Dado que existen varias tareas,
        cuando busca 'API' y filtra por estado 'Completada',
        entonces ve solo la tarea que cumple ambos criterios.
        """
        response = self.client.get(reverse('task_list'), {
            'search': 'API',
            'status': 'completed',
        })
        self.assertContains(response, 'Documentar API')
        self.assertNotContains(response, 'Auditoría de seguridad')

    def test_sin_resultados_muestra_lista_vacia(self):
        """
        ESCENARIO: Una búsqueda sin resultados muestra la lista vacía.

        Dado que ninguna tarea contiene el término buscado,
        cuando el usuario busca ese término,
        entonces la lista de tareas está vacía.
        """
        response = self.client.get(reverse('task_list'), {'search': 'xyzInexistente999'})
        self.assertEqual(len(response.context['tasks']), 0)


# ---------------------------------------------------------------------------
# RF-05: Visualización de tareas completadas y pendientes
# ---------------------------------------------------------------------------

class AcceptanceVisualizacionEstadosTest(TestCase):
    """
    REQUISITO: El sistema diferencia la visualización de tareas completadas y pendientes.
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='revisor', email='revisor@unimi.edu', password='Pass1234!',
        )
        self.client.login(username='revisor', password='Pass1234!')

    def test_dashboard_muestra_contadores_correctos(self):
        """
        ESCENARIO: El dashboard refleja el estado actual de las tareas del usuario.

        Dado que el usuario tiene tareas en distintos estados,
        cuando accede al dashboard,
        entonces los contadores muestran los valores correctos.
        """
        Task.objects.create(title='P1', created_by=self.user, status=Task.Status.PENDING)
        Task.objects.create(title='P2', created_by=self.user, status=Task.Status.PENDING)
        Task.objects.create(title='IP1', created_by=self.user, status=Task.Status.IN_PROGRESS)
        Task.objects.create(title='C1', created_by=self.user, status=Task.Status.COMPLETED)
        Task.objects.create(title='C2', created_by=self.user, status=Task.Status.COMPLETED)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.context['total_tasks'], 5)
        self.assertEqual(response.context['pending_tasks'], 2)
        self.assertEqual(response.context['in_progress_tasks'], 1)
        self.assertEqual(response.context['completed_tasks'], 2)

    def test_vista_completadas_solo_muestra_completadas(self):
        """
        ESCENARIO: La sección de completadas solo contiene tareas en ese estado.

        Dado que el usuario tiene tareas completadas y pendientes,
        cuando accede a la vista de completadas,
        entonces solo aparecen las tareas completadas.
        """
        Task.objects.create(title='Pendiente 1', created_by=self.user, status=Task.Status.PENDING)
        Task.objects.create(title='Completada 1', created_by=self.user, status=Task.Status.COMPLETED)
        Task.objects.create(title='Completada 2', created_by=self.user, status=Task.Status.COMPLETED)
        response = self.client.get(reverse('task_completed'))
        self.assertContains(response, 'Completada 1')
        self.assertContains(response, 'Completada 2')
        self.assertNotContains(response, 'Pendiente 1')

    def test_marcar_tarea_como_completada_via_edicion(self):
        """
        ESCENARIO: Un usuario marca una tarea como completada editándola.

        Dado que existe una tarea pendiente,
        cuando el usuario la edita y cambia el estado a 'completed',
        entonces la tarea aparece en la vista de completadas.
        """
        task = Task.objects.create(
            title='Tarea por completar', created_by=self.user, status=Task.Status.PENDING,
        )
        self.client.post(reverse('task_update', kwargs={'pk': task.pk}), {
            'title': 'Tarea por completar',
            'description': '',
            'status': Task.Status.COMPLETED,
            'priority': Task.Priority.MEDIUM,
            'assigned_to': '',
            'due_date': '',
        })
        response = self.client.get(reverse('task_completed'))
        self.assertContains(response, 'Tarea por completar')

    def test_lista_general_muestra_todos_los_estados(self):
        """
        ESCENARIO: La lista general de tareas muestra tareas de todos los estados.

        Dado que el usuario tiene tareas en distintos estados,
        cuando accede a la lista de tareas sin filtros,
        entonces ve tareas de todos los estados.
        """
        Task.objects.create(title='Pendiente', created_by=self.user, status=Task.Status.PENDING)
        Task.objects.create(title='En progreso', created_by=self.user, status=Task.Status.IN_PROGRESS)
        Task.objects.create(title='Completada', created_by=self.user, status=Task.Status.COMPLETED)
        response = self.client.get(reverse('task_list'))
        self.assertContains(response, 'Pendiente')
        self.assertContains(response, 'En progreso')
        self.assertContains(response, 'Completada')


# ---------------------------------------------------------------------------
# RF-06: Gestión de perfiles de usuario
# ---------------------------------------------------------------------------

class AcceptanceGestionPerfilTest(TestCase):
    """
    REQUISITO: El sistema permite a los usuarios gestionar su perfil y contraseña.
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='usuario_perfil',
            email='perfil@unimi.edu',
            password='Pass1234!',
            first_name='Ana',
            last_name='López',
        )
        self.client.login(username='usuario_perfil', password='Pass1234!')

    def test_ver_perfil_propio(self):
        """
        ESCENARIO: El usuario puede ver su página de perfil.

        Dado que el usuario está autenticado,
        cuando accede a /accounts/profile/,
        entonces ve su información personal y el formulario de edición.
        """
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('user_form', response.context)
        self.assertIn('profile_form', response.context)

    def test_editar_nombre_y_apellido(self):
        """
        ESCENARIO: El usuario actualiza su nombre y apellido en el perfil.

        Dado que el usuario accede a la página de perfil,
        cuando envía el formulario con nuevos valores para nombre y apellido,
        entonces los cambios se persisten en la base de datos.
        """
        self.client.post(reverse('profile'), {
            'first_name': 'María',
            'last_name': 'García',
            'email': 'perfil@unimi.edu',
            'bio': '',
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'María')
        self.assertEqual(self.user.last_name, 'García')

    def test_editar_biografia(self):
        """
        ESCENARIO: El usuario actualiza su biografía en el perfil extendido.

        Dado que el usuario accede a la página de perfil,
        cuando envía una nueva biografía,
        entonces la bio del perfil queda actualizada.
        """
        self.client.post(reverse('profile'), {
            'first_name': 'Ana',
            'last_name': 'López',
            'email': 'perfil@unimi.edu',
            'bio': 'Ingeniera de software apasionada por el testing.',
        })
        self.user.profile.refresh_from_db()
        self.assertEqual(
            self.user.profile.bio,
            'Ingeniera de software apasionada por el testing.',
        )

    def test_cambiar_contrasena_exitosamente(self):
        """
        ESCENARIO: El usuario cambia su contraseña con éxito.

        Dado que el usuario conoce su contraseña actual,
        cuando envía el formulario de cambio con la nueva contraseña,
        entonces puede iniciar sesión con la nueva contraseña y no con la antigua.
        """
        self.client.post(reverse('change_password'), {
            'old_password': 'Pass1234!',
            'new_password1': 'NuevaClave9876!',
            'new_password2': 'NuevaClave9876!',
        })
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NuevaClave9876!'))
        self.assertFalse(self.user.check_password('Pass1234!'))

    def test_cambio_contrasena_incorrecto_no_modifica(self):
        """
        ESCENARIO: Ingresar la contraseña actual incorrecta no cambia la contraseña.

        Dado que el usuario no recuerda bien su contraseña actual,
        cuando envía el formulario con la contraseña actual incorrecta,
        entonces el sistema rechaza el cambio y la contraseña permanece igual.
        """
        self.client.post(reverse('change_password'), {
            'old_password': 'ClaveIncorrecta!',
            'new_password1': 'NuevaClave9876!',
            'new_password2': 'NuevaClave9876!',
        })
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('Pass1234!'))
