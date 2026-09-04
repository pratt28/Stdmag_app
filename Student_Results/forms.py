from django import forms
from django.forms import formset_factory
from StudentManage_app.models import Student, Subject, Teacher, Department
from .models import ExamType, StudentResult, SemesterGradeSheet


class ExamTypeForm(forms.ModelForm):
    class Meta:
        model = ExamType
        fields = ['name', 'code', 'raw_max_marks', 'weightage', 'order']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., End Semester Exam'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., END_SEM'}),
            'raw_max_marks': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 60'}),
            'weightage': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 60'}),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '1, 2, 3...'}),
        }


class UploadMarksForm(forms.Form):
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.none(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="-- Select Subject --"
    )
    exam_type = forms.ModelChoiceField(
        queryset=ExamType.objects.all().order_by('order'),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="-- Select Exam Type --"
    )
    semester = forms.ChoiceField(
        choices=Subject.SEMESTER_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    year = forms.ChoiceField(
        choices=Subject.YEAR_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    exam_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        required=False
    )
    
    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        if teacher:
            from StudentManage_app.models import TeacherSubject
            assigned_subject_ids = TeacherSubject.objects.filter(
                teacher=teacher, is_active=True
            ).values_list('subject_id', flat=True)
            self.fields['subject'].queryset = Subject.objects.filter(
                id__in=assigned_subject_ids
            ).order_by('department__name', 'year', 'semester', 'subject_name')


class MarkEntryForm(forms.Form):
    student_id = forms.IntegerField(widget=forms.HiddenInput())
    marks_obtained = forms.DecimalField(
        max_digits=6, decimal_places=2, required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control marks-input', 'placeholder': 'Marks', 'step': '0.01', 'min': '0'})
    )
    is_absent = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input absent-checkbox'})
    )


MarkEntryFormSet = formset_factory(MarkEntryForm, extra=0)


class ResultFilterForm(forms.Form):
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False, empty_label="All Departments")
    year = forms.ChoiceField(choices=[('', 'All Years')] + list(Subject.YEAR_CHOICES), required=False)
    semester = forms.ChoiceField(choices=[('', 'All Semesters')] + list(Subject.SEMESTER_CHOICES), required=False)
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(), required=False, empty_label="All Subjects")
    exam_type = forms.ModelChoiceField(queryset=ExamType.objects.all(), required=False, empty_label="All Exam Types")
    grade = forms.ChoiceField(choices=[('', 'All Grades'), ('O','O'), ('A+','A+'), ('A','A'), ('B+','B+'), ('B','B'), ('C','C'), ('P','P'), ('F','F')], required=False)
    roll_number = forms.CharField(required=False, widget=forms.TextInput(attrs={'placeholder': 'Search Roll Number'}))


class CalculateGradesForm(forms.Form):
    semester = forms.ChoiceField(choices=Subject.SEMESTER_CHOICES)
    year = forms.ChoiceField(choices=Subject.YEAR_CHOICES)
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False, empty_label="All Departments")


class PublishGradesForm(forms.Form):
    semester = forms.ChoiceField(choices=Subject.SEMESTER_CHOICES)
    year = forms.ChoiceField(choices=Subject.YEAR_CHOICES)
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False, empty_label="All Departments")