from django import forms
from django.contrib.auth.models import User
from .models import Task


class TaskForm(forms.ModelForm):
    """Formulario para crear y editar tareas."""

    class Meta:
        model = Task
        fields = ['title', 'description', 'status', 'priority', 'assigned_to', 'due_date']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Escribe el título de la tarea',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe la tarea...',
            }),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
            'due_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_to'].queryset = User.objects.all()
        self.fields['assigned_to'].empty_label = '— Sin asignar —'


class TaskFilterForm(forms.Form):
    """Formulario para filtrar tareas."""
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por título o descripción...',
        }),
    )
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'Todos los estados')] + list(Task.Status.choices),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    priority = forms.ChoiceField(
        required=False,
        choices=[('', 'Todas las prioridades')] + list(Task.Priority.choices),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    assignment = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Todas las tareas'),
            ('assigned_to_me', 'Asignadas a mí'),
            ('created_by_me', 'Creadas por mí'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
