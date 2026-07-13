# from django import forms
# from django.forms import formset_factory
# from decimal import Decimal
# from StudentManage_app.models import Subject, Department, Student
# from .models import ExamType, StudentResult, SemesterGradeSheet


# class ExamTypeForm(forms.ModelForm):
#     """Form to create/edit exam types."""
#     class Meta:
#         model = ExamType
#         fields = ['name', 'code', 'weightage']
#         widgets = {
#             'name': forms.TextInput(attrs={
#                 'class': 'form-control',
#                 'placeholder': 'e.g., Mid Term Exam'
#             }),
#             'code': forms.TextInput(attrs={
#                 'class': 'form-control',
#                 'placeholder': 'e.g., MID_TERM'
#             }),
#             'weightage': forms.NumberInput(attrs={
#                 'class': 'form-control',
#                 'placeholder': 'e.g., 30',
#                 'min': '0',
#                 'max': '100',
#                 'step': '0.01'
#             }),
#         }


# class UploadMarksForm(forms.Form):
#     """Form to select subject, exam type, and session for marks entry."""
#     subject = forms.ChoiceField(
#         choices=[('', '-- Select Subject --')],
#         widget=forms.Select(attrs={'class': 'form-control'}),
#     )
#     exam_type = forms.ModelChoiceField(
#         queryset=ExamType.objects.all(),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         empty_label="-- Select Exam Type --"
#     )
#     semester = forms.ChoiceField(
#         choices=[('', '-- Select Semester --')] + list(Subject.SEMESTER_CHOICES),
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     year = forms.ChoiceField(
#         choices=[('', '-- Select Year --')] + list(Subject.YEAR_CHOICES),
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     max_marks = forms.DecimalField(
#         initial=100.00,
#         min_value=1,
#         max_value=500,
#         widget=forms.NumberInput(attrs={
#             'class': 'form-control',
#             'placeholder': 'Maximum Marks'
#         })
#     )
#     exam_date = forms.DateField(
#         widget=forms.DateInput(attrs={
#             'class': 'form-control',
#             'type': 'date'
#         })
#     )

#     def __init__(self, *args, teacher=None, **kwargs):
#         super().__init__(*args, **kwargs)
        
#         # Show ALL subjects, not just teacher's department
#         subjects = Subject.objects.all().select_related('department')
        
#         # Group subjects by "Department | Year, Semester"
#         grouped_choices = {}
#         for subject in subjects:
#             group_key = f"{subject.department.name} | {subject.year}, {subject.semester}"
#             if group_key not in grouped_choices:
#                 grouped_choices[group_key] = []
#             grouped_choices[group_key].append((str(subject.id), subject.subject_name))
        
#         # Convert to optgroup format
#         choices = [('', '-- Select Subject --')]
#         for group, items in grouped_choices.items():
#             choices.append((group, items))
        
#         self.fields['subject'].choices = choices
        
        

# class MarkEntryForm(forms.Form):
#     """Individual mark entry form for each student."""
#     student_id = forms.IntegerField(widget=forms.HiddenInput())
#     marks_obtained = forms.DecimalField(
#         min_value=0,
#         max_digits=5,
#         decimal_places=2,
#         required=False,
#         widget=forms.NumberInput(attrs={
#             'class': 'form-control marks-input',
#             'placeholder': '0.00',
#             'step': '0.01'
#         })
#     )
#     is_absent = forms.BooleanField(
#         required=False,
#         widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
#     )

# # This MUST be at module level, not inside a class or function
# MarkEntryFormSet = formset_factory(MarkEntryForm, extra=0)



# class ResultFilterForm(forms.Form):
#     """Form to filter results view."""
#     department = forms.ChoiceField(
#         required=False,
#         choices=[('', 'All Departments')],
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     year = forms.ChoiceField(
#         required=False,
#         choices=[('', 'All Years')] + list(Subject.YEAR_CHOICES),
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     semester = forms.ChoiceField(
#         required=False,
#         choices=[('', 'All Semesters')] + list(Subject.SEMESTER_CHOICES),
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     subject = forms.ModelChoiceField(
#         required=False,
#         queryset=Subject.objects.all(),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         empty_label="All Subjects"
#     )
#     exam_type = forms.ModelChoiceField(
#         required=False,
#         queryset=ExamType.objects.all(),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         empty_label="All Exams"
#     )
#     grade = forms.ChoiceField(
#         required=False,
#         choices=[('', 'All Grades'), ('O', 'O'), ('A+', 'A+'), ('A', 'A'), 
#                  ('B+', 'B+'), ('B', 'B'), ('C', 'C'), ('P', 'P'), ('F', 'F')],
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     roll_number = forms.CharField(
#         required=False,
#         widget=forms.TextInput(attrs={
#             'class': 'form-control',
#             'placeholder': 'Search Roll Number'
#         })
#     )

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         dept_choices = [('', 'All Departments')] + [(d.id, d.name) for d in Department.objects.all()]
#         self.fields['department'].choices = dept_choices



# class CalculateGradesForm(forms.Form):
#     """Form to trigger grade calculation for a semester."""
#     semester = forms.ChoiceField(
#         choices=Subject.SEMESTER_CHOICES,
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     year = forms.ChoiceField(
#         choices=Subject.YEAR_CHOICES,
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     confirm = forms.BooleanField(
#         required=True,
#         label="I confirm that all marks have been entered correctly",
#         widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
#     )


# class PublishGradesForm(forms.Form):
#     """Form to publish grades for a semester."""
#     semester = forms.ChoiceField(
#         choices=Subject.SEMESTER_CHOICES,
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     year = forms.ChoiceField(
#         choices=Subject.YEAR_CHOICES,
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     confirm = forms.BooleanField(
#         required=True,
#         label="I confirm that grades are verified and ready to publish",
#         widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
#     )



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