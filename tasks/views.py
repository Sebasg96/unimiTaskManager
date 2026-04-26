from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.db.models import Q, Count
from .models import Task
from .forms import TaskForm, TaskFilterForm


@login_required
def home(request):
    """Dashboard principal con resumen de tareas."""
    user = request.user
    user_tasks = Task.objects.filter(
        Q(created_by=user) | Q(assigned_to=user)
    ).distinct()

    context = {
        'total_tasks': user_tasks.count(),
        'pending_tasks': user_tasks.filter(status=Task.Status.PENDING).count(),
        'in_progress_tasks': user_tasks.filter(status=Task.Status.IN_PROGRESS).count(),
        'completed_tasks': user_tasks.filter(status=Task.Status.COMPLETED).count(),
        'recent_tasks': user_tasks[:5],
    }
    return render(request, 'home.html', context)


class TaskListView(LoginRequiredMixin, ListView):
    """Lista de tareas con filtros y búsqueda."""
    model = Task
    template_name = 'tasks/task_list.html'
    context_object_name = 'tasks'
    paginate_by = 10

    def get_queryset(self):
        queryset = Task.objects.filter(
            Q(created_by=self.request.user) | Q(assigned_to=self.request.user)
        ).distinct()

        # Búsqueda por texto
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )

        # Filtro por estado
        status = self.request.GET.get('status', '')
        if status:
            queryset = queryset.filter(status=status)

        # Filtro por prioridad
        priority = self.request.GET.get('priority', '')
        if priority:
            queryset = queryset.filter(priority=priority)

        # Filtro por asignación
        assignment = self.request.GET.get('assignment', '')
        if assignment == 'assigned_to_me':
            queryset = queryset.filter(assigned_to=self.request.user)
        elif assignment == 'created_by_me':
            queryset = queryset.filter(created_by=self.request.user)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = TaskFilterForm(self.request.GET)
        return context


class TaskDetailView(LoginRequiredMixin, DetailView):
    """Detalle de una tarea."""
    model = Task
    template_name = 'tasks/task_detail.html'
    context_object_name = 'task'


class TaskCreateView(LoginRequiredMixin, CreateView):
    """Crear nueva tarea."""
    model = Task
    form_class = TaskForm
    template_name = 'tasks/task_form.html'
    success_url = reverse_lazy('task_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Tarea creada exitosamente.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Crear Nueva Tarea'
        return context


class TaskUpdateView(LoginRequiredMixin, UpdateView):
    """Editar una tarea existente."""
    model = Task
    form_class = TaskForm
    template_name = 'tasks/task_form.html'
    success_url = reverse_lazy('task_list')

    def form_valid(self, form):
        messages.success(self.request, 'Tarea actualizada exitosamente.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Editar Tarea'
        return context


class TaskDeleteView(LoginRequiredMixin, DeleteView):
    """Eliminar una tarea."""
    model = Task
    template_name = 'tasks/task_confirm_delete.html'
    success_url = reverse_lazy('task_list')
    context_object_name = 'task'

    def form_valid(self, form):
        messages.success(self.request, 'Tarea eliminada exitosamente.')
        return super().form_valid(form)


class TaskCompletedView(LoginRequiredMixin, ListView):
    """Vista de tareas completadas."""
    model = Task
    template_name = 'tasks/task_completed.html'
    context_object_name = 'tasks'
    paginate_by = 10

    def get_queryset(self):
        return Task.objects.filter(
            Q(created_by=self.request.user) | Q(assigned_to=self.request.user),
            status=Task.Status.COMPLETED,
        ).distinct()
