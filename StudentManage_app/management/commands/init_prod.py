from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group, Permission


class Command(BaseCommand):
    help = 'Initialize production database with superuser and groups'

    def handle(self, *args, **options):
        # Create superuser if it doesn't exist
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='Victus28',
                email='pratyushprakashsahoo28@example.com',  # Change this
                password='Sahoo909090'  # Change this!
            )
            self.stdout.write(self.style.SUCCESS('Created superuser "Victus28" with email "pratyushprakashsahoo28@example.com"'))
        else:
            self.stdout.write('Superuser already exists')

        # Create Staff group with permissions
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

        # Create Viewer group
        viewer, created = Group.objects.get_or_create(name='Viewer')
        if created:
            viewer.permissions.set(Permission.objects.filter(codename__icontains='view'))
            self.stdout.write(self.style.SUCCESS('Created Viewer group with view permissions'))

        self.stdout.write(self.style.SUCCESS('Initialization complete!'))