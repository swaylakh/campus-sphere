from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from api.models import (
    Club,
    ClubMembership,
    Course,
    Enrollment,
    Event,
    EventParticipation,
    Hostel,
    Occupancy,
    Room,
    User,
)

DEFAULT_PASSWORD = 'campus123'

STUDENTS = [
    ('2023A7PS0466G', 'Arnav Adivi', 'arnav@campus.edu'),
    ('2023A7PS0375G', 'Siddhant Kedia', 'siddhant@campus.edu'),
    ('2023A7PS0404G', 'Jayant Choudhary', 'jayant@campus.edu'),
    ('2023A7PS0478G', 'Vraj Shah', 'vraj@campus.edu'),
    ('2023A7PS0363G', 'Tejas Singh Sodhi', 'tejas@campus.edu'),
    ('2023A7PS0368G', 'Swayam Lakhotia', 'swayam@campus.edu'),
    ('2022A3PS0112G', 'Riya Menon', 'riya@campus.edu'),
    ('2024A7PS0891G', 'Kabir Rao', 'kabir@campus.edu'),
]

COURSES = [
    ('CS F211', 'Data Structures and Algorithms'),
    ('CS F213', 'Object Oriented Programming'),
    ('CS F303', 'Computer Networks'),
    ('MATH F211', 'Mathematics III'),
    ('ECON F211', 'Principles of Economics'),
]

CLUBS = [
    ('Coding Club', 'Technical', 'Competitive programming, hackathons and open source.'),
    ('Music Society', 'Cultural', 'Campus band, open mics and the annual concert.'),
    ('Robotics Club', 'Technical', 'Builds autonomous robots for inter-college contests.'),
    ('Debate Union', 'Literary', 'Parliamentary debate and MUN training.'),
]

HOSTELS = [
    ('Krishna Bhawan', 'North Campus', 'Dr. R. Iyer'),
    ('Gandhi Bhawan', 'South Campus', 'Dr. S. Banerjee'),
]


class Command(BaseCommand):
    help = 'Seeds the database with demo data for local development and manual testing.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Delete existing demo data before seeding.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['flush']:
            self.stdout.write('Flushing existing demo data...')
            EventParticipation.objects.all().delete()
            Event.objects.all().delete()
            ClubMembership.objects.all().delete()
            Club.objects.all().delete()
            Occupancy.objects.all().delete()
            Room.objects.all().delete()
            Hostel.objects.all().delete()
            Enrollment.objects.all().delete()
            Course.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()

        users = self._seed_users()
        courses = self._seed_courses(users)
        hostels = self._seed_hostels(users)
        clubs = self._seed_clubs(users)
        self._seed_events(clubs, users)

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('Demo data seeded.'))
        self.stdout.write(
            f'  {len(users)} students, {len(courses)} courses, '
            f'{len(hostels)} hostels, {len(clubs)} clubs'
        )
        self.stdout.write('')
        self.stdout.write('Log in with any of these (all share the same password):')
        self.stdout.write(f'  developer : DEV001        / {DEFAULT_PASSWORD}')
        self.stdout.write(f'  maintainer: MAINT001      / {DEFAULT_PASSWORD}')
        self.stdout.write(f'  student   : {STUDENTS[0][0]} / {DEFAULT_PASSWORD}')

    def _get_or_create_user(self, id_no, name, email, user_type):
        user = User.objects.filter(id_no=id_no).first()
        if user:
            return user
        extra = {'user_type': user_type}
        if user_type == 'developer':
            extra.update(is_staff=True, is_superuser=True)
        elif user_type == 'maintainer':
            extra['is_staff'] = True
        return User.objects.create_user(
            id_no=id_no, email=email, name=name, password=DEFAULT_PASSWORD, **extra
        )

    def _seed_users(self):
        self.stdout.write('Seeding users...')
        self._get_or_create_user('DEV001', 'Dev Admin', 'dev@campus.edu', 'developer')
        self._get_or_create_user('MAINT001', 'Campus Maintainer', 'maintainer@campus.edu', 'maintainer')
        return [
            self._get_or_create_user(id_no, name, email, 'user')
            for id_no, name, email in STUDENTS
        ]

    def _seed_courses(self, users):
        self.stdout.write('Seeding courses and enrollments...')
        courses = []
        for course_id, course_name in COURSES:
            course, _ = Course.objects.get_or_create(
                course_id=course_id, defaults={'course_name': course_name}
            )
            courses.append(course)

        # Give every student a rotating slice of the catalogue so "My Courses"
        # differs per user rather than showing the whole list.
        for index, user in enumerate(users):
            for offset in range(3):
                course = courses[(index + offset) % len(courses)]
                Enrollment.objects.get_or_create(user=user, course=course)
        return courses

    def _seed_hostels(self, users):
        self.stdout.write('Seeding hostels, rooms and occupancies...')
        hostels = []
        for hostel_name, location, warden in HOSTELS:
            hostel, _ = Hostel.objects.get_or_create(
                hostel_name=hostel_name,
                defaults={'location': location, 'warden': warden, 'total_rooms': 10},
            )
            for number in range(101, 111):
                Room.objects.get_or_create(hostel=hostel, room_number=str(number))
            hostels.append(hostel)

        # Assign the first six students; the rest stay unassigned so the
        # "Assign Me" flow has something to act on.
        rooms = list(Room.objects.filter(hostel=hostels[0]).order_by('room_number'))
        for user, room in zip(users[:6], rooms):
            if not Occupancy.objects.filter(occupant=user, to_date__isnull=True).exists():
                Occupancy.objects.create(
                    occupant=user, room=room, from_date=date.today() - timedelta(days=120)
                )
        return hostels

    def _seed_clubs(self, users):
        self.stdout.write('Seeding clubs and memberships...')
        clubs = []
        for name, club_type, description in CLUBS:
            club, _ = Club.objects.get_or_create(
                name=name, defaults={'type': club_type, 'description': description}
            )
            clubs.append(club)

        for index, club in enumerate(clubs):
            leader = users[index % len(users)]
            ClubMembership.objects.get_or_create(
                user=leader, club=club, defaults={'role': 'leader'}
            )
            for offset in range(1, 4):
                member = users[(index + offset) % len(users)]
                ClubMembership.objects.get_or_create(
                    user=member, club=club, defaults={'role': 'member'}
                )
        return clubs

    def _seed_events(self, clubs, users):
        self.stdout.write('Seeding events (past and future)...')
        now = timezone.now()
        schedule = [
            (clubs[0], 'Intra-College Hackathon', 'Lab Complex 302', 14),
            (clubs[1], 'Open Mic Night', 'Amphitheatre', 5),
            (clubs[2], 'Line Follower Contest', 'Workshop Hall', 21),
            (clubs[3], 'Parliamentary Debate Finals', 'Seminar Hall B', 3),
            (clubs[0], 'Intro to Git Workshop', 'Lab Complex 201', -20),
            (clubs[1], 'Annual Concert', 'Main Auditorium', -45),
        ]

        for club, name, location, day_offset in schedule:
            target = now + timedelta(days=day_offset)
            if Event.objects.filter(club=club, name=name).exists():
                continue
            # Event.save() rejects past dates, so past events are created in the
            # future and backdated with an UPDATE that bypasses model validation.
            event = Event.objects.create(
                club=club,
                name=name,
                date_time=now + timedelta(days=abs(day_offset)),
                location=location,
                description=f'{name}, organised by {club.name}.',
            )
            if day_offset < 0:
                Event.objects.filter(pk=event.pk).update(date_time=target)
                event.refresh_from_db()

            for user in users[:4]:
                EventParticipation.objects.get_or_create(
                    user=user, event=event, defaults={'attended': day_offset < 0}
                )
