"""Tests unitarios para los formularios de la app tasks."""
from django.test import TestCase
from django.contrib.auth.models import User
from tasks.forms import TaskForm, TaskFilterForm
from tasks.models import Task


class TaskFormTest(TestCase):
    """Tests para el formulario de creación y edición de tareas."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        self.valid_data = {
            'title': 'Nueva tarea',
            'description': 'Descripción de la tarea',
            'status': Task.Status.PENDING,
            'priority': Task.Priority.MEDIUM,
            'assigned_to': '',
            'due_date': '',
        }

    # --- Validez del formulario ---

    def test_valid_form(self):
        """El formulario es válido con datos mínimos correctos."""
        form = TaskForm(data=self.valid_data)
        self.assertTrue(form.is_valid())

    def test_title_is_required(self):
        """El campo título es obligatorio."""
        data = {**self.valid_data, 'title': ''}
        form = TaskForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)

    def test_description_is_optional(self):
        """La descripción es opcional."""
        data = {**self.valid_data, 'description': ''}
        form = TaskForm(data=data)
        self.assertTrue(form.is_valid())

    def test_due_date_is_optional(self):
        """La fecha límite es opcional."""
        data = {**self.valid_data, 'due_date': ''}
        form = TaskForm(data=data)
        self.assertTrue(form.is_valid())

    def test_assigned_to_is_optional(self):
        """El campo assigned_to es opcional (puede quedar en blanco)."""
        data = {**self.valid_data, 'assigned_to': ''}
        form = TaskForm(data=data)
        self.assertTrue(form.is_valid())

    def test_valid_due_date_format(self):
        """El formulario acepta una fecha límite en formato YYYY-MM-DD."""
        data = {**self.valid_data, 'due_date': '2030-12-31'}
        form = TaskForm(data=data)
        self.assertTrue(form.is_valid())

    def test_valid_form_with_assigned_user(self):
        """El formulario es válido asignando la tarea a un usuario existente."""
        data = {**self.valid_data, 'assigned_to': self.user.pk}
        form = TaskForm(data=data)
        self.assertTrue(form.is_valid())

    # --- Campo assigned_to ---

    def test_assigned_to_queryset_includes_all_users(self):
        """El queryset de assigned_to incluye todos los usuarios registrados."""
        other = User.objects.create_user(username='other', password='pass')
        form = TaskForm()
        qs = form.fields['assigned_to'].queryset
        self.assertIn(self.user, qs)
        self.assertIn(other, qs)

    def test_assigned_to_empty_label(self):
        """El campo assigned_to tiene la opción vacía '— Sin asignar —'."""
        form = TaskForm()
        self.assertEqual(form.fields['assigned_to'].empty_label, '— Sin asignar —')

    # --- Widgets y clases Bootstrap ---

    def test_title_widget_has_form_control_class(self):
        """El widget del título tiene la clase Bootstrap 'form-control'."""
        form = TaskForm()
        self.assertIn('form-control', form.fields['title'].widget.attrs.get('class', ''))

    def test_status_widget_has_form_select_class(self):
        """El widget del estado tiene la clase Bootstrap 'form-select'."""
        form = TaskForm()
        self.assertIn('form-select', form.fields['status'].widget.attrs.get('class', ''))

    def test_priority_widget_has_form_select_class(self):
        """El widget de prioridad tiene la clase Bootstrap 'form-select'."""
        form = TaskForm()
        self.assertIn('form-select', form.fields['priority'].widget.attrs.get('class', ''))

    def test_description_widget_has_form_control_class(self):
        """El widget de descripción tiene la clase Bootstrap 'form-control'."""
        form = TaskForm()
        self.assertIn('form-control', form.fields['description'].widget.attrs.get('class', ''))

    # --- Campos incluidos ---

    def test_fields_included(self):
        """El formulario incluye todos los campos esperados."""
        form = TaskForm()
        for field in ['title', 'description', 'status', 'priority', 'assigned_to', 'due_date']:
            self.assertIn(field, form.fields)

    def test_created_by_not_in_form(self):
        """El campo created_by no está expuesto en el formulario (se asigna en la vista)."""
        form = TaskForm()
        self.assertNotIn('created_by', form.fields)


class TaskFilterFormTest(TestCase):
    """Tests para el formulario de filtrado de tareas."""

    def test_empty_form_is_valid(self):
        """El formulario de filtros vacío es válido (todos los campos son opcionales)."""
        form = TaskFilterForm(data={})
        self.assertTrue(form.is_valid())

    def test_filter_by_search_text(self):
        """El formulario acepta texto de búsqueda."""
        form = TaskFilterForm(data={'search': 'reunión de equipo'})
        self.assertTrue(form.is_valid())

    def test_filter_by_status_pending(self):
        """El formulario acepta filtro por estado 'pending'."""
        form = TaskFilterForm(data={'status': 'pending'})
        self.assertTrue(form.is_valid())

    def test_filter_by_status_in_progress(self):
        """El formulario acepta filtro por estado 'in_progress'."""
        form = TaskFilterForm(data={'status': 'in_progress'})
        self.assertTrue(form.is_valid())

    def test_filter_by_status_completed(self):
        """El formulario acepta filtro por estado 'completed'."""
        form = TaskFilterForm(data={'status': 'completed'})
        self.assertTrue(form.is_valid())

    def test_filter_by_priority_low(self):
        """El formulario acepta filtro por prioridad baja."""
        form = TaskFilterForm(data={'priority': 'low'})
        self.assertTrue(form.is_valid())

    def test_filter_by_priority_high(self):
        """El formulario acepta filtro por prioridad alta."""
        form = TaskFilterForm(data={'priority': 'high'})
        self.assertTrue(form.is_valid())

    def test_filter_assigned_to_me(self):
        """El formulario acepta filtro 'assigned_to_me'."""
        form = TaskFilterForm(data={'assignment': 'assigned_to_me'})
        self.assertTrue(form.is_valid())

    def test_filter_created_by_me(self):
        """El formulario acepta filtro 'created_by_me'."""
        form = TaskFilterForm(data={'assignment': 'created_by_me'})
        self.assertTrue(form.is_valid())

    def test_all_filters_combined(self):
        """El formulario acepta todos los filtros aplicados simultáneamente."""
        form = TaskFilterForm(data={
            'search': 'reunión',
            'status': 'pending',
            'priority': 'high',
            'assignment': 'created_by_me',
        })
        self.assertTrue(form.is_valid())

    def test_fields_included(self):
        """El formulario incluye los campos de búsqueda y filtro esperados."""
        form = TaskFilterForm()
        for field in ['search', 'status', 'priority', 'assignment']:
            self.assertIn(field, form.fields)
