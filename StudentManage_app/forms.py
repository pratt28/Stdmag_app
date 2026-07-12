from django import forms
from dal import autocomplete
from .models import (Student,Department,Subject,AttendanceSession,Attendance,Teacher,StudentResult,ExamType, StudentResult, SemesterGradeSheet)
from django.db.models import Q
from django.forms import formset_factory
from decimal import Decimal



class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['name', 'roll_no', 'email', 'phone', 'department', 
                  'year', 'gender', 'dob', 'address', 'photo', 'is_student_active']
        widgets = {
            # in html this looks like <input type="text" class="form-control">
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'roll_no': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'year': forms.Select(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'dob': forms.DateInput(attrs={'type': 'date','class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control'}),
            'is_student_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        
        #for setting default password for new students
    def save(self, commit=True):
        student = super().save(commit=False)
        
        # Set default password if not already set
        if not student.password_hash or student.password_hash == '':
            student.set_password('student123')
        
        if commit:
            student.save()
        return student
        
class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = '__all__'
        widgets = {'name': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Department Name'}),
                   'hod': forms.Select(attrs={'class': 'form-control'}),
        }
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
        # Only show active teachers in the dropdown
            self.fields['hod'].queryset = Teacher.objects.filter(status=True)
            self.fields['hod'].required = False
            self.fields['hod'].empty_label = "— Select HOD —"

    
        
class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = '__all__'
        widgets = {
            'subject_name': forms.TextInput(attrs={'class': 'form-control'}),
            'subject_code': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'year': forms.Select(attrs={'class': 'form-control'}),
            'semester': forms.Select(attrs={'class': 'form-control'}),
        }
class SubjectSelectForm(forms.Form):
    """Form to select an existing subject from database"""
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all().order_by('subject_name'),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="---no subject selected---"
    )        

class AttendanceSessionForm(forms.ModelForm):
    """Form for creating attendance sessions"""
    
    class Meta:
        model = AttendanceSession
        fields = ['subject', 'date', 'period', 'start_time', 'end_time']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'period': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Period 1, Morning Session'}),
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Don't render the default subject field - we'll use our custom HTML
        self.fields['subject'].widget = forms.HiddenInput()


class BulkAttendanceForm(forms.Form):
    """Dynamic form for taking bulk attendance"""
    def __init__(self, students, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for student in students:
            self.fields[f'student_{student.id}'] = forms.ChoiceField(
                choices=Attendance.STATUS_CHOICES,
                initial='Present',
                required=True,
                widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
            )
            self.fields[f'remark_{student.id}'] = forms.CharField(
                required=False,
                widget=forms.TextInput(attrs={
                    'class': 'form-control form-control-sm',
                    'placeholder': 'Remark (optional)'
                })
            )


class AttendanceFilterForm(forms.Form):
    """Form for filtering attendance reports"""
    # subject = forms.ModelChoiceField(
    #     queryset=Subject.objects.all(),
    #     required=False,
    #     widget=forms.Select(attrs={'class': 'form-select'})
    # )
    # student = forms.ModelChoiceField(
    #     queryset=Student.objects.all(),
    #     required=False,
    #     widget=forms.Select(attrs={'class': 'form-select'})
    # )
    subject = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search subject name...',
            'class': 'form-control',
        })
    )
    
    student = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search student',
            'class': 'form-control',
        })
    )
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    status = forms.ChoiceField(
        choices=[('', 'All')] + list(Attendance.STATUS_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    checkin_method = forms.ChoiceField(
        choices=[('', 'All')] + list(Attendance.CHECKIN_METHODS),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

class QRCheckinForm(forms.Form):
    """Form for student QR code self check-in"""
    roll_no = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your roll number',
            'autofocus': True
        })
    )
    student_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your full name'
        })
    )


# class LowAttendanceFilterForm(forms.Form):
#     """Form for filtering low attendance report"""
#     threshold = forms.IntegerField(
#         min_value=0,
#         max_value=100,
#         initial=75,
#         widget=forms.NumberInput(attrs={
#             'class': 'form-control',
#             'placeholder': 'Threshold %'
#         })
#     )

class LowAttendanceFilterForm(forms.Form):
    threshold = forms.IntegerField(
        min_value=0,
        max_value=100,
        initial=75,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'threshold-input',  # Custom class
            'placeholder': '75',
            'min': '0',
            'max': '100',
        })
    )

# class ExamTypeForm(forms.ModelForm):
#     """Form for creating exam types"""
#     class Meta:
#         model = ExamType
#         fields = ['name', 'code', 'weightage']
#         widgets = {
#             'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Mid-Term Examination'}),
#             'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., MID'}),
#             'weightage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '100'}),
#         }


# class MarksUploadForm(forms.Form):
#     """Form for uploading marks for multiple students"""
#     subject = forms.ModelChoiceField(
#         queryset=Subject.objects.all().order_by('department__name', 'year', 'semester', 'subject_name'),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         label="Subject"
#     )
#     exam_type = forms.ModelChoiceField(
#         queryset=ExamType.objects.all().order_by('name'),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         label="Exam Type"
#     )
#     exam_date = forms.DateField(
#         widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
#         label="Exam Date",
#         required=False
#     )
#     max_marks = forms.DecimalField(
#         initial=100.00,
#         widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
#         label="Maximum Marks"
#     )
    
#     def __init__(self, teacher=None, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         if teacher:
#             from .models import TeacherSubject
#             assigned_subject_ids = TeacherSubject.objects.filter(
#                 teacher=teacher, is_active=True
#             ).values_list('subject_id', flat=True)
            
#             self.fields['subject'].queryset = Subject.objects.filter(
#                 Q(id__in=assigned_subject_ids) | Q(department=teacher.department)
#             ).distinct().order_by('subject_name')


# class SingleMarkEntryForm(forms.ModelForm):
#     """Form for entering marks for a single student"""
#     class Meta:
#         model = StudentResult
#         fields = ['marks_obtained', 'max_marks', 'exam_date']
#         widgets = {
#             'marks_obtained': forms.NumberInput(attrs={
#                 'class': 'form-control',
#                 'step': '0.01',
#                 'min': '0',
#                 'placeholder': 'Enter marks'
#             }),
#             'max_marks': forms.NumberInput(attrs={
#                 'class': 'form-control',
#                 'step': '0.01',
#                 'readonly': 'readonly'
#             }),
#             'exam_date': forms.DateInput(attrs={
#                 'type': 'date',
#                 'class': 'form-control'
#             }),
#         }


# class ResultFilterForm(forms.Form):
#     """Form for filtering results"""
#     department = forms.ModelChoiceField(
#         queryset=None,
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         required=False,
#         empty_label="All Departments"
#     )
#     year = forms.ChoiceField(
#         choices=[('', 'All Years')] + list(Subject.YEAR_CHOICES),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         required=False
#     )
#     semester = forms.ChoiceField(
#         choices=[('', 'All Semesters')] + list(Subject.SEMESTER_CHOICES),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         required=False
#     )
#     subject = forms.ModelChoiceField(
#         queryset=Subject.objects.all(),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         required=False,
#         empty_label="All Subjects"
#     )
#     exam_type = forms.ModelChoiceField(
#         queryset=ExamType.objects.all(),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         required=False,
#         empty_label="All Exam Types"
#     )
    
#     def __init__(self, *args, **kwargs):
#         from .models import Department
#         super().__init__(*args, **kwargs)
#         self.fields['department'].queryset = Department.objects.all().order_by('name')


# class GradePublishForm(forms.Form):
#     """Form for publishing grades"""
#     semester = forms.ChoiceField(
#         choices=Subject.SEMESTER_CHOICES,
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     year = forms.ChoiceField(
#         choices=Subject.YEAR_CHOICES,
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
#     confirm_publish = forms.BooleanField(
#         required=True,
#         widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
#         label="I confirm that all marks have been verified and I want to publish the grades"
#     )


# ============================================================
# RESULTS MANAGEMENT FORMS
# Add these at the bottom of your existing forms.py
# ============================================================


#8.7.26(pratyush)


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


# class MarksUploadForm(forms.Form):
#     """Form to select subject, exam type, and session for marks entry."""
#     subject = forms.ModelChoiceField(
#         queryset=Subject.objects.all(),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         empty_label="-- Select Subject --"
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
#         if teacher:
#             self.fields['subject'].queryset = Subject.objects.filter(
#                 department=teacher.department
#             )


# class MarkEntryForm(forms.Form):
#     """Individual mark entry form for each student."""
#     student_id = forms.IntegerField(widget=forms.HiddenInput())
#     marks_obtained = forms.DecimalField(
#         min_value=0,
#         max_digits=5,
#         decimal_places=2,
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
#         from .models import Department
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


# ============================================================
# RESULTS MANAGEMENT FORMS
# Add these at the bottom of your existing forms.py
# ============================================================

from django.forms import formset_factory


class ExamTypeForm(forms.ModelForm):
    """Form to create/edit exam types."""
    class Meta:
        model = ExamType
        fields = ['name', 'code', 'weightage']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Mid Term Exam'
            }),
            'code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., MID_TERM'
            }),
            'weightage': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., 30',
                'min': '0',
                'max': '100',
                'step': '0.01'
            }),
        }


# class UploadMarksForm(forms.Form):
#     """Form to select subject, exam type, and session for marks entry."""
#     subject = forms.ModelChoiceField(
#         queryset=Subject.objects.all(),
#         widget=forms.Select(attrs={'class': 'form-control'}),
#         empty_label="-- Select Subject --"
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
#         if teacher:
#             self.fields['subject'].queryset = Subject.objects.filter(
#                 department=teacher.department
#             )
class UploadMarksForm(forms.Form):
    """Form to select subject, exam type, and session for marks entry."""
    subject = forms.ChoiceField(
        choices=[('', '-- Select Subject --')],
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    exam_type = forms.ModelChoiceField(
        queryset=ExamType.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="-- Select Exam Type --"
    )
    semester = forms.ChoiceField(
        choices=[('', '-- Select Semester --')] + list(Subject.SEMESTER_CHOICES),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    year = forms.ChoiceField(
        choices=[('', '-- Select Year --')] + list(Subject.YEAR_CHOICES),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    max_marks = forms.DecimalField(
        initial=100.00,
        min_value=1,
        max_value=500,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Maximum Marks'
        })
    )
    exam_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Show ALL subjects, not just teacher's department
        subjects = Subject.objects.all().select_related('department')
        
        # Group subjects by "Department | Year, Semester"
        grouped_choices = {}
        for subject in subjects:
            group_key = f"{subject.department.name} | {subject.year}, {subject.semester}"
            if group_key not in grouped_choices:
                grouped_choices[group_key] = []
            grouped_choices[group_key].append((str(subject.id), subject.subject_name))
        
        # Convert to optgroup format
        choices = [('', '-- Select Subject --')]
        for group, items in grouped_choices.items():
            choices.append((group, items))
        
        self.fields['subject'].choices = choices
        
        
# class MarkEntryForm(forms.Form):
#     """Individual mark entry form for each student."""
#     student_id = forms.IntegerField(widget=forms.HiddenInput())
#     marks_obtained = forms.DecimalField(
#         min_value=0,
#         max_digits=5,
#         decimal_places=2,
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


# MarkEntryFormSet = formset_factory(MarkEntryForm, extra=0)


class MarkEntryForm(forms.Form):
    """Individual mark entry form for each student."""
    student_id = forms.IntegerField(widget=forms.HiddenInput())
    marks_obtained = forms.DecimalField(
        min_value=0,
        max_digits=5,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control marks-input',
            'placeholder': '0.00',
            'step': '0.01'
        })
    )
    is_absent = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

# This MUST be at module level, not inside a class or function
MarkEntryFormSet = formset_factory(MarkEntryForm, extra=0)



class ResultFilterForm(forms.Form):
    """Form to filter results view."""
    department = forms.ChoiceField(
        required=False,
        choices=[('', 'All Departments')],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    year = forms.ChoiceField(
        required=False,
        choices=[('', 'All Years')] + list(Subject.YEAR_CHOICES),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    semester = forms.ChoiceField(
        required=False,
        choices=[('', 'All Semesters')] + list(Subject.SEMESTER_CHOICES),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    subject = forms.ModelChoiceField(
        required=False,
        queryset=Subject.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="All Subjects"
    )
    exam_type = forms.ModelChoiceField(
        required=False,
        queryset=ExamType.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="All Exams"
    )
    grade = forms.ChoiceField(
        required=False,
        choices=[('', 'All Grades'), ('O', 'O'), ('A+', 'A+'), ('A', 'A'), 
                 ('B+', 'B+'), ('B', 'B'), ('C', 'C'), ('P', 'P'), ('F', 'F')],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    roll_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search Roll Number'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        dept_choices = [('', 'All Departments')] + [(d.id, d.name) for d in Department.objects.all()]
        self.fields['department'].choices = dept_choices


class CalculateGradesForm(forms.Form):
    """Form to trigger grade calculation for a semester."""
    semester = forms.ChoiceField(
        choices=Subject.SEMESTER_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    year = forms.ChoiceField(
        choices=Subject.YEAR_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    confirm = forms.BooleanField(
        required=True,
        label="I confirm that all marks have been entered correctly",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )


class PublishGradesForm(forms.Form):
    """Form to publish grades for a semester."""
    semester = forms.ChoiceField(
        choices=Subject.SEMESTER_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    year = forms.ChoiceField(
        choices=Subject.YEAR_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    confirm = forms.BooleanField(
        required=True,
        label="I confirm that grades are verified and ready to publish",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )