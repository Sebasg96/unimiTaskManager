"""Tests unitarios para los modelos de la app tasks."""
from datetime import date, timedelta
from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from tasks.models import Task


class TaskModelTest(TestCase):
    """Tests para el modelo Task: campos, propiedades y relaciones."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        self.task = Task.objects.create(
            title='Tarea de prueba',
            description='Descripción de prueba',
            status=Task.Status.PENDING,
            priority=Task.Priority.MEDIUM,
            created_by=self.user,
        )

    # --- Método __str__ ---

    def test_str_returns_title(self):
        """El __str__ devuelve el título de la tarea."""
        self.assertEqual(str(self.task), 'Tarea de prueba')

    # --- Valores por defecto ---

    def test_default_status_is_pending(self):
        """El estado por defecto de una tarea nueva es 'pending'."""
        task = Task.objects.create(title='Sin estado', created_by=self.user)
        self.assertEqual(task.status, Task.Status.PENDING)

    def test_default_priority_is_medium(self):
        """La prioridad por defecto de una tarea nueva es 'medium'."""
        task = Task.objects.create(title='Sin prioridad', created_by=self.user)
        self.assertEqual(task.priority, Task.Priority.MEDIUM)

    def test_description_is_optional(self):
        """La descripción puede estar vacía."""
        task = Task.objects.create(title='Sin descripción', created_by=self.user)
        self.assertEqual(task.description, '')

    def test_assigned_to_is_optional(self):
        """Una tarea puede no tener usuario asignado."""
        task = Task.objects.create(title='Sin asignar', created_by=self.user)
        self.assertIsNone(task.assigned_to)

    def test_due_date_is_optional(self):
        """Una tarea puede no tener fecha límite."""
        task = Task.objects.create(title='Sin fecha', created_by=self.user)
        self.assertIsNone(task.due_date)

    def test_created_at_is_set_automatically(self):
        """El campo created_at se asigna automáticamente."""
        self.assertIsNotNone(self.task.created_at)

    def test_updated_at_is_set_automatically(self):
        """El campo updated_at se asigna automáticamente."""
        self.assertIsNotNone(self.task.updated_at)

    # --- Choices ---

    def test_status_choices_values(self):
        """Los valores del choice Status son los correctos."""
        self.assertEqual(Task.Status.PENDING, 'pending')
        self.assertEqual(Task.Status.IN_PROGRESS, 'in_progress')
        self.assertEqual(Task.Status.COMPLETED, 'completed')

    def test_priority_choices_values(self):
        """Los valores del choice Priority son los correctos."""
        self.assertEqual(Task.Priority.LOW, 'low')
        self.assertEqual(Task.Priority.MEDIUM, 'medium')
        self.assertEqual(Task.Priority.HIGH, 'high')

    # --- get_absolute_url ---

    def test_get_absolute_url_contains_pk(self):
        """get_absolute_url incluye la pk de la tarea en la URL."""
        url = self.task.get_absolute_url()
        self.assertIn(str(self.task.pk), url)

    def test_get_absolute_url_matches_task_detail(self):
        """get_absolute_url apunta a la vista task_detail."""
        expected = reverse('task_detail', kwargs={'pk': self.task.pk})
        self.assertEqual(self.task.get_absolute_url(), expected)

    # --- Propiedad is_overdue ---

    def test_is_overdue_true_when_past_due_and_not_completed(self):
        """is_overdue es True cuando la fecha venció y la tarea no está completada."""
        self.task.due_date = date.today() - timedelta(days=1)
        self.task.save()
        self.assertTrue(self.task.is_overdue)

    def test_is_overdue_false_when_due_date_is_today(self):
        """is_overdue es False cuando la fecha límite es hoy."""
        self.task.due_date = date.today()
        self.task.save()
        self.assertFalse(self.task.is_overdue)

    def test_is_overdue_false_when_due_date_in_future(self):
        """is_overdue es False cuando la fecha límite es futura."""
        self.task.due_date = date.today() + timedelta(days=5)
        self.task.save()
        self.assertFalse(self.task.is_overdue)

    def test_is_overdue_false_when_completed_even_if_past_due(self):
        """is_overdue es False para tareas completadas aunque tengan fecha vencida."""
        self.task.due_date = date.today() - timedelta(days=3)
        self.task.status = Task.Status.COMPLETED
        self.task.save()
        self.assertFalse(self.task.is_overdue)

    def test_is_overdue_false_when_no_due_date(self):
        """is_overdue es False cuando no hay fecha límite definida."""
        self.task.due_date = None
        self.task.save()
        self.assertFalse(self.task.is_overdue)

    # --- Relaciones ---

    def test_created_by_relation(self):
        """El campo created_by apunta al usuario creador."""
        self.assertEqual(self.task.created_by, self.user)

    def test_task_appears_in_created_tasks(self):
        """La tarea aparece en created_tasks del usuario creador."""
        self.assertIn(self.task, self.user.created_tasks.all())

    def test_assigned_to_relation(self):
        """El campo assigned_to apunta al usuario asignado."""
        other = User.objects.create_user(username='other', password='pass')
        self.task.assigned_to = other
        self.task.save()
        self.assertEqual(self.task.assigned_to, other)

    def test_task_appears_in_assigned_tasks(self):
        """La tarea aparece en assigned_tasks del usuario asignado."""
        other = User.objects.create_user(username='other', password='pass')
        self.task.assigned_to = other
        self.task.save()
        self.assertIn(self.task, other.assigned_tasks.all())

    def test_assigned_to_set_null_on_user_delete(self):
        """assigned_to pasa a NULL cuando el usuario asignado es eliminado."""
        other = User.objects.create_user(username='other', password='pass')
        self.task.assigned_to = other
        self.task.save()
        other.delete()
        self.task.refresh_from_db()
        self.assertIsNone(self.task.assigned_to)

    def test_task_deleted_on_creator_delete(self):
        """La tarea se elimina en cascada cuando su creador es eliminado."""
        task_id = self.task.id
        self.user.delete()
        self.assertFalse(Task.objects.filter(id=task_id).exists())

    # --- Ordenamiento ---

    def test_default_ordering_newest_first(self):
        """Las tareas se ordenan por fecha de creación descendente (más nueva primero)."""
        newer = Task.objects.create(title='Tarea nueva', created_by=self.user)
        tasks = list(Task.objects.all())
        self.assertEqual(tasks[0], newer)
        self.assertEqual(tasks[1], self.task)

    # --- Meta ---

    def test_verbose_name(self):
        """El verbose_name del modelo es 'Tarea'."""
        self.assertEqual(Task._meta.verbose_name, 'Tarea')

    def test_verbose_name_plural(self):
        """El verbose_name_plural del modelo es 'Tareas'."""
        self.assertEqual(Task._meta.verbose_name_plural, 'Tareas')
