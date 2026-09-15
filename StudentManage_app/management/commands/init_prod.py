from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group, Permission
from django.db import IntegrityError


class Command(BaseCommand):
    help = 'Initialize production database with superuser and groups'

    def handle(self, *args, **options):
        # Create superuser if it doesn't exist
        try:
            if not User.objects.filter(username='Victus28').exists():
                User.objects.create_superuser(
                    username='Victus28',
                    email='pratyushprakashsahoo28@example.com',
                    password='Sahoo909090'
                )
                self.stdout.write(self.style.SUCCESS('Created superuser "Victus28"'))
            else:
                self.stdout.write('Superuser "Victus28" already exists - skipping')
        except IntegrityError:
            self.stdout.write(self.style.WARNING('Superuser already exists (race condition) - continuing'))

        # Create Staff group
        staff, created = Group.objects.get_or_create(name='Staff')
        if created:
            staff_perms = Permission.objects.filter(
                codename__in=[
                    'add_student', 'change_student', 'delete_student', 'view_student',
                    'add_department', 'change_department', 'view_department',
                    'add_subject', 'change_subject', 'delete_subject', 'view_subject',
                ]
            )
            staff.permissions.set(staff_perms)
            self.stdout.write(self.style.SUCCESS('Created Staff group with 11 permissions'))
        else:
            self.stdout.write('Staff group already exists - skipping')

        # Create Viewer group
        viewer, created = Group.objects.get_or_create(name='Viewer')
        if created:
            viewer.permissions.set(Permission.objects.filter(codename__icontains='view'))
            self.stdout.write(self.style.SUCCESS('Created Viewer group with view permissions'))
        else:
            self.stdout.write('Viewer group already exists - skipping')

        self.stdout.write(self.style.SUCCESS('Initialization complete!'))