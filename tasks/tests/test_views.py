"""Tests de integración para las vistas de la app tasks."""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from tasks.models import Task


class HomeViewTest(TestCase):
    """Tests para el dashboard principal."""

    def setUp(self):
        self.client = Client()
        self.url = reverse('home')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )

    def test_requires_login(self):
        """El dashboard requiere autenticación."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_returns_200_for_authenticated_user(self):
        """El dashboard responde HTTP 200 para un usuario autenticado."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_context_contains_task_counts(self):
        """El contexto incluye los contadores de tareas."""
        self.client.login(username='testuser', password='testpass123')
        Task.objects.create(title='Pendiente', created_by=self.user, status=Task.Status.PENDING)
        Task.objects.create(title='En progreso', created_by=self.user, status=Task.Status.IN_PROGRESS)
        Task.objects.create(title='Completada', created_by=self.user, status=Task.Status.COMPLETED)
        response = self.client.get(self.url)
        self.assertEqual(response.context['total_tasks'], 3)
        self.assertEqual(response.context['pending_tasks'], 1)
        self.assertEqual(response.context['in_progress_tasks'], 1)
        self.assertEqual(response.context['completed_tasks'], 1)

    def test_shows_only_user_related_tasks(self):
        """El dashboard solo cuenta tareas del usuario (creadas o asignadas)."""
        other = User.objects.create_user(username='other', password='pass')
        Task.objects.create(title='Mi tarea', created_by=self.user)
        Task.objects.create(title='Tarea ajena', created_by=other)
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.context['total_tasks'], 1)

    def test_shows_assigned_tasks_in_count(self):
        """El dashboard cuenta tareas asignadas al usuario aunque no las haya creado."""
        other = User.objects.create_user(username='other', password='pass')
        Task.objects.create(title='Asignada a mí', created_by=other, assigned_to=self.user)
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.context['total_tasks'], 1)

    def test_context_contains_recent_tasks(self):
        """El contexto incluye las tareas recientes."""
        self.client.login(username='testuser', password='testpass123')
        Task.objects.create(title='Tarea reciente', created_by=self.user)
        response = self.client.get(self.url)
        self.assertIn('recent_tasks', response.context)


class TaskListViewTest(TestCase):
    """Tests para la lista de tareas con filtros."""

    def setUp(self):
        self.client = Client()
        self.url = reverse('task_list')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        self.task = Task.objects.create(
            title='Tarea de prueba',
            description='Descripción de prueba',
            status=Task.Status.PENDING,
            priority=Task.Priority.HIGH,
            created_by=self.user,
        )

    def test_requires_login(self):
        """La lista de tareas requiere autenticación."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_returns_200_for_authenticated_user(self):
        """La lista de tareas responde HTTP 200."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_shows_user_tasks(self):
        """La lista muestra las tareas del usuario autenticado."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertContains(response, 'Tarea de prueba')

    def test_hides_other_user_tasks(self):
        """La lista no muestra tareas de otros usuarios."""
        other = User.objects.create_user(username='other', password='pass')
        Task.objects.create(title='Tarea ajena', created_by=other)
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertNotContains(response, 'Tarea ajena')

    def test_context_contains_filter_form(self):
        """La lista incluye el formulario de filtros en el contexto."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertIn('filter_form', response.context)

    # --- Filtro por búsqueda ---

    def test_search_filter_matches_title(self):
        """El filtro de búsqueda encuentra tareas por título."""
        self.client.login(username='testuser', password='testpass123')
        Task.objects.create(title='Reunión de equipo', created_by=self.user)
        response = self.client.get(self.url, {'search': 'Reunión'})
        self.assertContains(response, 'Reunión de equipo')
        self.assertNotContains(response, 'Tarea de prueba')

    def test_search_filter_matches_description(self):
        """El filtro de búsqueda encuentra tareas por descripción."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url, {'search': 'Descripción de prueba'})
        self.assertContains(response, 'Tarea de prueba')

    def test_search_filter_is_case_insensitive(self):
        """El filtro de búsqueda no distingue mayúsculas y minúsculas."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url, {'search': 'TAREA DE PRUEBA'})
        self.assertContains(response, 'Tarea de prueba')

    def test_search_filter_no_results(self):
        """El filtro de búsqueda devuelve lista vacía si no hay coincidencias."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url, {'search': 'xyzinexistente'})
        self.assertEqual(len(response.context['tasks']), 0)

    # --- Filtro por estado ---

    def test_status_filter_pending(self):
        """El filtro por estado 'pending' muestra solo tareas pendientes."""
        self.client.login(username='testuser', password='testpass123')
        Task.objects.create(title='Tarea ya finalizada', created_by=self.user, status=Task.Status.COMPLETED)
        response = self.client.get(self.url, {'status': 'pending'})
        self.assertContains(response, 'Tarea de prueba')
        self.assertNotContains(response, 'Tarea ya finalizada')

    def test_status_filter_completed(self):
        """El filtro por estado 'completed' muestra solo tareas completadas."""
        self.client.login(username='testuser', password='testpass123')
        Task.objects.create(title='Completada', created_by=self.user, status=Task.Status.COMPLETED)
        response = self.client.get(self.url, {'status': 'completed'})
        self.assertContains(response, 'Completada')
        self.assertNotContains(response, 'Tarea de prueba')

    def test_status_filter_in_progress(self):
        """El filtro por estado 'in_progress' muestra solo tareas en progreso."""
        self.client.login(username='testuser', password='testpass123')
        Task.objects.create(
            title='En progreso', created_by=self.user, status=Task.Status.IN_PROGRESS,
        )
        response = self.client.get(self.url, {'status': 'in_progress'})
        self.assertContains(response, 'En progreso')
        self.assertNotContains(response, 'Tarea de prueba')

    # --- Filtro por prioridad ---

    def test_priority_filter_high(self):
        """El filtro por prioridad 'high' muestra solo tareas de alta prioridad."""
        self.client.login(username='testuser', password='testpass123')
        Task.objects.create(title='Baja prioridad', created_by=self.user, priority=Task.Priority.LOW)
        response = self.client.get(self.url, {'priority': 'high'})
        self.assertContains(response, 'Tarea de prueba')
        self.assertNotContains(response, 'Baja prioridad')

    def test_priority_filter_low(self):
        """El filtro por prioridad 'low' muestra solo tareas de baja prioridad."""
        self.client.login(username='testuser', password='testpass123')
        Task.objects.create(title='Baja prioridad', created_by=self.user, priority=Task.Priority.LOW)
        response = self.client.get(self.url, {'priority': 'low'})
        self.assertContains(response, 'Baja prioridad')
        self.assertNotContains(response, 'Tarea de prueba')

    # --- Filtro por asignación ---

    def test_assignment_filter_assigned_to_me(self):
        """El filtro 'assigned_to_me' muestra solo tareas asignadas al usuario."""
        other = User.objects.create_user(username='other', password='pass')
        Task.objects.create(
            title='Asignada a mí', created_by=other, assigned_to=self.user,
        )
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url, {'assignment': 'assigned_to_me'})
        self.assertContains(response, 'Asignada a mí')
        self.assertNotContains(response, 'Tarea de prueba')

    def test_assignment_filter_created_by_me(self):
        """El filtro 'created_by_me' muestra solo tareas creadas por el usuario."""
        other = User.objects.create_user(username='other', password='pass')
        Task.objects.create(title='Ajena asignada', created_by=other, assigned_to=self.user)
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url, {'assignment': 'created_by_me'})
        self.assertContains(response, 'Tarea de prueba')
        self.assertNotContains(response, 'Ajena asignada')


class TaskDetailViewTest(TestCase):
    """Tests para la vista de detalle de una tarea."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        self.task = Task.objects.create(
            title='Tarea detalle',
            description='Descripción detallada de la tarea',
            created_by=self.user,
        )
        self.url = reverse('task_detail', kwargs={'pk': self.task.pk})

    def test_requires_login(self):
        """El detalle de tarea requiere autenticación."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_returns_200_for_authenticated_user(self):
        """El detalle de tarea responde HTTP 200."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_shows_task_title(self):
        """El detalle muestra el título de la tarea."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertContains(response, 'Tarea detalle')

    def test_shows_task_description(self):
        """El detalle muestra la descripción de la tarea."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertContains(response, 'Descripción detallada de la tarea')

    def test_returns_404_for_nonexistent_task(self):
        """El detalle devuelve HTTP 404 para una pk inexistente."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('task_detail', kwargs={'pk': 99999}))
        self.assertEqual(response.status_code, 404)

    def test_context_contains_task(self):
        """El contexto incluye el objeto tarea."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.context['task'], self.task)


class TaskCreateViewTest(TestCase):
    """Tests para la vista de creación de tareas."""

    def setUp(self):
        self.client = Client()
        self.url = reverse('task_create')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        self.valid_data = {
            'title': 'Nueva tarea creada',
            'description': 'Descripción de prueba',
            'status': Task.Status.PENDING,
            'priority': Task.Priority.MEDIUM,
            'assigned_to': '',
            'due_date': '',
        }

    def test_requires_login(self):
        """La creación de tareas requiere autenticación."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_get_returns_200(self):
        """El formulario de creación responde HTTP 200."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_get_uses_correct_template(self):
        """La vista de creación usa el template correcto."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'tasks/task_form.html')

    def test_post_creates_task(self):
        """El POST con datos válidos crea la tarea en la base de datos."""
        self.client.login(username='testuser', password='testpass123')
        self.client.post(self.url, self.valid_data)
        self.assertTrue(Task.objects.filter(title='Nueva tarea creada').exists())

    def test_post_sets_created_by(self):
        """El POST asigna automáticamente created_by al usuario autenticado."""
        self.client.login(username='testuser', password='testpass123')
        self.client.post(self.url, self.valid_data)
        task = Task.objects.get(title='Nueva tarea creada')
        self.assertEqual(task.created_by, self.user)

    def test_post_redirects_to_task_list(self):
        """El POST exitoso redirige a la lista de tareas."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(self.url, self.valid_data)
        self.assertRedirects(response, reverse('task_list'))

    def test_post_without_title_fails(self):
        """El POST sin título no crea la tarea."""
        self.client.login(username='testuser', password='testpass123')
        data = {**self.valid_data, 'title': ''}
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Task.objects.filter(title='').exists())

    def test_post_with_assigned_user(self):
        """El POST puede asignar la tarea a otro usuario."""
        other = User.objects.create_user(username='other', password='pass')
        self.client.login(username='testuser', password='testpass123')
        data = {**self.valid_data, 'assigned_to': other.pk}
        self.client.post(self.url, data)
        task = Task.objects.get(title='Nueva tarea creada')
        self.assertEqual(task.assigned_to, other)


class TaskUpdateViewTest(TestCase):
    """Tests para la vista de edición de tareas."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        self.task = Task.objects.create(
            title='Tarea original',
            description='Desc original',
            status=Task.Status.PENDING,
            priority=Task.Priority.MEDIUM,
            created_by=self.user,
        )
        self.url = reverse('task_update', kwargs={'pk': self.task.pk})

    def test_requires_login(self):
        """La edición de tareas requiere autenticación."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_get_returns_200(self):
        """El formulario de edición responde HTTP 200."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_get_prefills_current_values(self):
        """El formulario de edición viene pre-cargado con los valores actuales."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertContains(response, 'Tarea original')

    def test_post_updates_title(self):
        """El POST actualiza el título de la tarea."""
        self.client.login(username='testuser', password='testpass123')
        self.client.post(self.url, {
            'title': 'Tarea actualizada',
            'description': '',
            'status': Task.Status.IN_PROGRESS,
            'priority': Task.Priority.HIGH,
            'assigned_to': '',
            'due_date': '',
        })
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, 'Tarea actualizada')

    def test_post_updates_status(self):
        """El POST actualiza el estado de la tarea."""
        self.client.login(username='testuser', password='testpass123')
        self.client.post(self.url, {
            'title': 'Tarea original',
            'description': '',
            'status': Task.Status.COMPLETED,
            'priority': Task.Priority.MEDIUM,
            'assigned_to': '',
            'due_date': '',
        })
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.COMPLETED)

    def test_post_redirects_to_task_list(self):
        """El POST exitoso redirige a la lista de tareas."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(self.url, {
            'title': 'Tarea actualizada',
            'description': '',
            'status': Task.Status.PENDING,
            'priority': Task.Priority.MEDIUM,
            'assigned_to': '',
            'due_date': '',
        })
        self.assertRedirects(response, reverse('task_list'))


class TaskDeleteViewTest(TestCase):
    """Tests para la vista de eliminación de tareas."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        self.task = Task.objects.create(
            title='Tarea a eliminar',
            created_by=self.user,
        )
        self.url = reverse('task_delete', kwargs={'pk': self.task.pk})

    def test_requires_login(self):
        """La eliminación de tareas requiere autenticación."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_get_shows_confirmation_page(self):
        """El GET muestra la página de confirmación de eliminación."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tarea a eliminar')

    def test_get_uses_correct_template(self):
        """La vista de eliminación usa el template de confirmación."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'tasks/task_confirm_delete.html')

    def test_post_deletes_task(self):
        """El POST elimina la tarea de la base de datos."""
        self.client.login(username='testuser', password='testpass123')
        task_id = self.task.id
        self.client.post(self.url)
        self.assertFalse(Task.objects.filter(id=task_id).exists())

    def test_post_redirects_to_task_list(self):
        """El POST exitoso redirige a la lista de tareas."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse('task_list'))


class TaskCompletedViewTest(TestCase):
    """Tests para la vista de tareas completadas."""

    def setUp(self):
        self.client = Client()
        self.url = reverse('task_completed')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        Task.objects.create(
            title='Tarea pendiente', created_by=self.user, status=Task.Status.PENDING,
        )
        Task.objects.create(
            title='Tarea completada', created_by=self.user, status=Task.Status.COMPLETED,
        )

    def test_requires_login(self):
        """La vista de completadas requiere autenticación."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_returns_200_for_authenticated_user(self):
        """La vista de completadas responde HTTP 200."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_shows_only_completed_tasks(self):
        """La vista muestra únicamente tareas con estado 'completed'."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertContains(response, 'Tarea completada')
        self.assertNotContains(response, 'Tarea pendiente')

    def test_hides_other_user_completed_tasks(self):
        """La vista no muestra tareas completadas de otros usuarios."""
        other = User.objects.create_user(username='other', password='pass')
        Task.objects.create(title='Ajena completada', created_by=other, status=Task.Status.COMPLETED)
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertNotContains(response, 'Ajena completada')

    def test_empty_state_when_no_completed_tasks(self):
        """La vista devuelve lista vacía cuando no hay tareas completadas del usuario."""
        User.objects.create_user(username='newuser', password='pass')
        self.client.login(username='newuser', password='pass')
        response = self.client.get(self.url)
        self.assertEqual(len(response.context['tasks']), 0)
