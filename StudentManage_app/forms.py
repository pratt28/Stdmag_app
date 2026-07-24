from django import forms
from dal import autocomplete
from .models import (Student,Department,Subject,AttendanceSession,Attendance,Teacher)
from django.db.models import Q
from django.forms import formset_factory
from decimal import Decimal
import re
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator



# class StudentForm(forms.ModelForm):
#     class Meta:
#         model = Student
#         fields = ['name', 'roll_no', 'email', 'phone', 'department', 
#                   'year', 'gender', 'dob', 'address', 'photo', 'is_student_active']
#         widgets = {
#             # in html this looks like <input type="text" class="form-control">
#             'name': forms.TextInput(attrs={'class': 'form-control'}),
#             'roll_no': forms.TextInput(attrs={'class': 'form-control'}),
#             'email': forms.EmailInput(attrs={'class': 'form-control'}),
#             'phone': forms.TextInput(attrs={'class': 'form-control'}),
#             'department': forms.Select(attrs={'class': 'form-control'}),
#             'year': forms.Select(attrs={'class': 'form-control'}),
#             'gender': forms.Select(attrs={'class': 'form-control'}),
#             'dob': forms.DateInput(attrs={'type': 'date','class': 'form-control'}),
#             'address': forms.Textarea(attrs={'class': 'form-control'}),
#             'is_student_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
#         }
        
#         #for setting default password for new students
#     def save(self, commit=True):
#         student = super().save(commit=False)
        
#         # Set default password if not already set
#         if not student.password_hash or student.password_hash == '':
#             student.set_password('student123')
        
#         if commit:
#             student.save()
#         return student


class StudentForm(forms.ModelForm):
    phone_validator = RegexValidator(
        regex=r'^[0-9+\-\s]{10,15}$',
        message='Phone number must be 10-15 digits.',
        code='invalid_phone'
    )
    
    # Override phone field with validation
    phone = forms.CharField(validators=[phone_validator],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. +91 9876543210',
            'pattern': r'[0-9+\-\s]{10,15}',  # HTML5 validation
            'title': '10-15 digits only.'
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'student@example.com'
        })
    )
    
    class Meta:
        model = Student
        fields = ['name', 'roll_no', 'email', 'phone', 'department', 
                  'year', 'gender', 'dob', 'address', 'photo', 'is_student_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Enter full name'}),
            'roll_no': forms.TextInput(attrs={'class': 'form-control','placeholder': 'e.g.:11'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'year': forms.Select(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'dob': forms.DateInput(attrs={'type': 'date','class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control','rows': 5,'placeholder': 'Enter full address'}),
            'is_student_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

#Validate name contains only letters and spaces
    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if not name:
            raise ValidationError("Name is required.")
        if not re.match(r'^[a-zA-Z\s]+$', name):
            raise ValidationError("Name should only contain letters and spaces.")
        if len(name) < 2:
            raise ValidationError("Name must be at least 2 characters.")
        return name

#Validate roll number format and uniqueness
    def clean_roll_no(self):
        
        roll_no = self.cleaned_data.get('roll_no', '').strip().upper()
        if not roll_no:
            raise ValidationError("Roll number is required.")
        
        # Check uniqueness (excluding current instance when editing)
        queryset = Student.objects.filter(roll_no=roll_no)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)#while editing this will be excluded
        if queryset.exists():
            raise ValidationError(f"Roll number '{roll_no}' already exists.")
        
        return roll_no
    
    
#Validate phone number uniqueness   
    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if not phone:
            raise ValidationError("Phone number is required.")
        # Remove all non-digit characters for clean comparison
        digits_only = re.sub(r'\D', '', phone)
        
        if len(digits_only) < 10:
            raise ValidationError("Phone number must have at least 10 digits.")
        
        # ========== UNIQUENESS CHECK ==========
        queryset = Student.objects.filter(phone=phone)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise ValidationError(f"Phone number '{phone}' already exists.")
        
        # Also check if any other format of same number exists
        # (e.g., +91 98765 43210 vs 9876543210)
        queryset_digits = Student.objects.all()
        for student in queryset_digits:
            existing_digits = re.sub(r'\D', '', student.phone or '')
            if existing_digits == digits_only:
                if not (self.instance and self.instance.pk and student.pk == self.instance.pk):
                    raise ValidationError(
                        f"Phone number '{phone}' already exists (as '{student.phone}')."
                    )
        
        return phone
    
#Validate date of birth is not in the future
    def clean_dob(self):
        dob = self.cleaned_data.get('dob')
        if not dob:
            raise ValidationError("Date of birth is required.")
        
        from datetime import date
        if dob > date.today():
            raise ValidationError("Date of birth cannot be in the future.")
        
        # Optional: minimum age check (e.g., at least 15 years old)
        age = (date.today() - dob).days // 365
        if age < 15:
            raise ValidationError("Student must be at least 15 years old.")
        if age > 100:
            raise ValidationError("Please enter a valid date of birth.")
        
        return dob

#Validate email domain (optional) and uniqueness
    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if not email:
            raise ValidationError("Email is required.")
        
        # Check uniqueness (excluding current instance when editing)
        queryset = Student.objects.filter(email=email)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise ValidationError(f"Email '{email}' already exists.")
        
        return email

    def save(self, commit=True):
        student = super().save(commit=False)
        # Only set default password for NEW students 
        if not student.pk and (not student.password_hash or student.password_hash == ''):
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



import re
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from .models import Teacher, Department


class TeacherForm(forms.ModelForm):
    """Proper Django form for creating/editing teachers with full validation."""
    
    # Custom validators
    phone_validator = RegexValidator(
        regex=r'^[0-9+\-\s]{10,15}$',
        message='Phone number must be 10-15 digits. Only numbers, +, -, and spaces allowed.',
        code='invalid_phone'
    )
    
    # Override fields with validation and widgets
    teacher_id = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., PRF1001',
            'autocomplete': 'off'
        }),
        label='Teacher ID'
    )
    
    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter full name'
        }),
        label='Full Name'
    )
    
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'teacher@school.com'
        }),
        label='Email'
    )
    
    phone = forms.CharField(
        max_length=15,
        validators=[phone_validator],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '9876543210',
            'pattern': '[0-9+\\-\\s]{10,15}',
            'title': '10-15 digits only'
        }),
        label='Phone'
    )
    
    department = forms.ModelChoiceField(
        queryset=Department.objects.filter(),
        widget=forms.Select(attrs={
            'class': 'form-control'
        }),
        empty_label='— Select Department —',
        label='Department'
    )
    
    qualification = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., PhD, M.Tech'
        }),
        label='Qualification'
    )
    
    experience = forms.IntegerField(
        min_value=0,
        max_value=50,
        required=False,
        initial=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0',
            'min': '0',
            'max': '50'
        }),
        label='Experience (Years)'
    )
    
    joining_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        label='Joining Date'
    )
    
    # Password fields (NOT in model — handled in save)
    password = forms.CharField(
        min_length=6,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min 6 characters'
        }),
        label='Password'
    )
    
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Repeat password'
        }),
        label='Confirm Password'
    )
    
    is_teacher_admin = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Teacher Admin',
        help_text='Can manage other teachers and view all attendance records'
    )
    
    class Meta:
        model = Teacher
        # Only fields that exist in the model
        fields = ['teacher_id', 'name', 'email', 'phone', 'department', 
                  'qualification', 'experience', 'joining_date', 'is_teacher_admin']
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)  # Optional: track who created
        super().__init__(*args, **kwargs)
        
        # If editing, don't require password
        if self.instance and self.instance.pk:
            self.fields['password'].required = False
            self.fields['confirm_password'].required = False
            self.fields['password'].help_text = 'Leave blank to keep existing password'
    
    # ========== CLEAN METHODS ==========
    
    def clean_teacher_id(self):
        teacher_id = self.cleaned_data.get('teacher_id', '').strip().upper()
        
        if not teacher_id:
            raise ValidationError("Teacher ID is required.")
        
        if len(teacher_id) < 3:
            raise ValidationError("Teacher ID must be at least 3 characters.")
        
        # Check uniqueness
        queryset = Teacher.objects.filter(teacher_id__iexact=teacher_id)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise ValidationError(f"Teacher ID '{teacher_id}' already exists.")
        
        return teacher_id
    
    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        
        if not name:
            raise ValidationError("Name is required.")
        
        if not re.match(r'^[a-zA-Z\s]+$', name):
            raise ValidationError("Name should only contain letters and spaces.")
        
        if len(name) < 2:
            raise ValidationError("Name must be at least 2 characters.")
        
        return name
    
    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        
        if not email:
            raise ValidationError("Email is required.")
        
        # Check uniqueness
        queryset = Teacher.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise ValidationError(f"Email '{email}' already exists.")
        
        return email
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        
        if not phone:
            raise ValidationError("Phone is required.")
        
        digits_only = re.sub(r'\D', '', phone)
        if len(digits_only) < 10:
            raise ValidationError("Phone must have at least 10 digits.")
        
        # Check uniqueness
        queryset = Teacher.objects.filter(phone=phone)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise ValidationError(f"Phone '{phone}' already exists.")
        
        return phone
    
    def clean_experience(self):
        experience = self.cleaned_data.get('experience')
        if experience is None:
            return 0
        if experience < 0:
            raise ValidationError("Experience cannot be negative.")
        if experience > 50:
            raise ValidationError("Experience seems unrealistic (max 50 years).")
        return experience
    
    def clean_joining_date(self):
        joining_date = self.cleaned_data.get('joining_date')
        if not joining_date:
            return None
        
        from datetime import date
        if joining_date > date.today():
            raise ValidationError("Joining date cannot be in the future.")
        
        # Optional: cannot be before 1950
        if joining_date.year < 1950:
            raise ValidationError("Joining date seems too old.")
        
        return joining_date
    
    def clean(self):
        """Cross-field validation"""
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        # Only validate passwords for new teachers or if provided for existing
        if not self.instance.pk or password:
            if password and confirm_password and password != confirm_password:
                self.add_error('confirm_password', "Passwords do not match.")
            
            if password and len(password) < 6:
                self.add_error('password', "Password must be at least 6 characters.")
        
        return cleaned_data
    
    def save(self, commit=True):
        """Create teacher with hashed password"""
        teacher = super().save(commit=False)
        
        # Set password if provided (new teacher or password change)
        password = self.cleaned_data.get('password')
        if password:
            teacher.set_password(password)
        
        # Set status active by default
        if not teacher.pk:
            teacher.status = True
        
        if commit:
            teacher.save()
        
        return teacher