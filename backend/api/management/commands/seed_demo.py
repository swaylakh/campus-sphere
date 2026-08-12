"""
Seeds the database with BITS Pilani K K Birla Goa Campus data.

Hostels and the course list are real. Courses come from the CSIS Tentative
Course Allotment for Semester 1, 2026-27, with the instructor-in-charge as
published. Student accounts, club memberships, event dates and room
assignments are fabricated demo data.
"""

from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from api.models import (
    ApprovalStatus,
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
CAMPUS = 'BITS Pilani K K Birla Goa Campus'
ROOMS_PER_HOSTEL = 40

# --- Hostels -----------------------------------------------------------------
# DH1-6, AH1-9 and CH1-7. CH3 through CH7 are the girls' hostels.
GIRLS_HOSTELS = {'CH-3', 'CH-4', 'CH-5', 'CH-6', 'CH-7'}


def hostel_names():
    for prefix, count in (('DH', 6), ('AH', 9), ('CH', 7)):
        for number in range(1, count + 1):
            yield f'{prefix}-{number}'


# --- Courses -----------------------------------------------------------------
# (course_id, name, instructor, type, cross-listed code)
COURSES = [
    # First-degree CDCs
    ('CS F111', 'Computer Programming', 'Raunak Sunil Manekar', 'cdc', ''),
    ('CS F213', 'Object Oriented Programming', 'Swaroop Ravindra Joshi', 'cdc', 'MAC F212'),
    ('CS F214', 'Logic in Computer Science', 'A Baskar', 'cdc', ''),
    ('CS F215', 'Digital Design', 'Harikrishnan N. B.', 'cdc', ''),
    ('CS F222', 'Discrete Structures for Computer Science', 'Siddharth Gupta', 'cdc', 'ECON F222'),
    ('CS F301', 'Principles of Programming Languages', 'Ramprasad S. Joshi', 'cdc', ''),
    ('CS F342', 'Computer Architecture', 'Kanchan Manna', 'cdc', 'ECON F342'),
    ('CS F351', 'Theory of Computation', 'Bharat M. Deshpande', 'cdc', ''),
    ('CS F362', 'Programming Languages & Compiler Construction', 'Santonu Sarkar', 'cdc', ''),
    ('CS F372', 'Operating Systems', 'Arnab Kumar Paul', 'cdc', ''),
    ('MAC F312', 'Foundations of Data Science', 'Snehanshu Saha', 'cdc', ''),
    ('BITS F240', 'Introduction to Environment & Sustainable System Engineering',
     'RMIT Instructor', 'cdc', ''),

    # Higher-degree CDCs
    ('CS G525', 'Advanced Computer Networks', 'Vinayak Naik', 'cdc', ''),
    ('CS G526', 'Advanced Algorithms and Complexity', 'Aniket Basu Roy', 'cdc', ''),
    ('CS G623', 'Advanced Operating Systems', 'Biju K. Raveendran', 'cdc', ''),

    # Quantum information programme
    ('CS F316', 'Quantum Architecture and Programming', 'Kunal Kishore Korgaonkar', 'cdc', ''),
    ('QT G514', 'Quantum Communication and Networks', 'Kunal Kishore Korgaonkar', 'cdc', ''),

    # Discipline electives
    ('BITS F364', 'Human-Computer Interaction', 'Manideepa Mukherjee', 'elective', ''),
    ('BITS F445', 'Neural Networks and Applications', 'Sujith Thomas', 'elective', ''),
    ('BITS F453', 'Computational Learning Theory', 'Aditya Challa', 'elective', ''),
    ('BITS F463', 'Cryptography', 'Sanjay Kumar Sahay', 'elective', ''),
    ('BITS F464', 'Machine Learning', 'Anand Narasimhamurthy', 'elective', ''),
    ('BITS F471', 'Introduction to Large Language Models', 'Tanmay Tulsidas Verlekar', 'elective', ''),
    ('CS F320', 'Foundations of Data Science', 'Snehanshu Saha', 'elective', ''),
    ('CS F407', 'Artificial Intelligence', 'Ashwin Srinivasan', 'elective', ''),
    ('CS F422', 'Parallel Computing', 'Gargi Sanket Prabhu', 'elective', ''),
    ('CS F434', 'Data Science for Healthcare', 'Neena Goveas', 'elective', ''),
    ('CS F469', 'Information Retrieval', 'Amitava Das', 'elective', ''),
    ('CS G516', 'Advanced Database Systems', 'Shubhangi K. Gawali', 'elective', ''),
    ('CS G518', 'Internet of Things: Design and Development', 'Sougata Sen', 'elective', ''),
    ('CS G520', 'Advanced Data Mining', 'Hemant Rathore', 'elective', ''),
    ('CS G541', 'Pervasive Computing', 'Surjya Ghosh', 'elective', ''),
    ('MATH F432', 'Applied Statistical Methods', 'Sravan Danda', 'elective', ''),
    ('MATH F441', 'Discrete Mathematical Structures', 'Bharat M. Deshpande', 'elective', ''),
]

# --- Students ----------------------------------------------------------------
# (id_no, name, email, gender)
STUDENTS = [
    ('2023A7PS0368G', 'Swayam Lakhotia', 'f20230368@goa.bits-pilani.ac.in', 'male'),
    ('2023A7PS0375G', 'Siddhant Kedia', 'f20230375@goa.bits-pilani.ac.in', 'male'),
    ('2023A7PS0404G', 'Jayant Choudhary', 'f20230404@goa.bits-pilani.ac.in', 'male'),
    ('2023A7PS0478G', 'Vraj Shah', 'f20230478@goa.bits-pilani.ac.in', 'male'),
    ('2023A7PS0363G', 'Tejas Singh Sodhi', 'f20230363@goa.bits-pilani.ac.in', 'male'),
    ('2023A7PS0512G', 'Ananya Iyer', 'f20230512@goa.bits-pilani.ac.in', 'female'),
    ('2023A7PS0533G', 'Meera Nair', 'f20230533@goa.bits-pilani.ac.in', 'female'),
    ('2024A7PS0611G', 'Riya Menon', 'f20240611@goa.bits-pilani.ac.in', 'female'),
    ('2024A7PS0642G', 'Kabir Rao', 'f20240642@goa.bits-pilani.ac.in', 'male'),
    ('2022A7PS0189G', 'Sanya Kulkarni', 'f20220189@goa.bits-pilani.ac.in', 'female'),
    ('2022A7PS0221G', 'Rohan Pillai', 'f20220221@goa.bits-pilani.ac.in', 'male'),
]

# --- Clubs -------------------------------------------------------------------
# Student bodies and festivals at BITS Goa.
CLUBS = [
    # Festivals
    ('Quark', 'Technical Festival', 'The campus technical festival.'),
    ('Waves', 'Cultural Festival', 'The campus cultural festival.'),
    ('Spree', 'Sports Festival', 'The inter-college sports festival.'),

    # Technical
    ('AlgoManiaX', 'Technical', 'The coding club: competitive programming and development.'),
    ('Electronics and Robotics Club', 'Technical',
     'Embedded systems, circuit design and robotics builds.'),
    ('BITSkrieg', 'Technical', 'The cybersecurity club: CTFs, exploits and security research.'),
    ('SEDS Celestia', 'Technical',
     'Students for the Exploration and Development of Space: astronomy, '
     'astrophotography and observation nights.'),

    # Cultural
    ('MuSoc', 'Cultural', 'The music society: the campus band, open mics and the annual concert.'),
    ('UniPhi', 'Cultural', 'The dance club: choreography and inter-college competitions.'),
    ('Drama Club', 'Cultural', 'Stage plays, street theatre and improv.'),
    ('Arts and Deco', 'Cultural', 'Design, illustration, installations and campus decor.'),
    ('Department of Photography', 'Cultural', 'Campus photography and videography.'),
    ('Fashion Club', 'Cultural', 'Styling, runway shows and design showcases.'),

    # Literary
    ('Literary and Debating Club', 'Literary',
     'The LDC: parliamentary debate, MUN training and literary events.'),
    ('BITS Herald', 'Literary', 'The campus publication: reporting, features and reviews.'),

    # Social service
    ('Nirmaan', 'Social Service', 'Student-run social service and community outreach.'),
]

# --- Events ------------------------------------------------------------------
# (club, name, venue, days from now -- negative means it already happened)
EVENTS = [
    ('AlgoManiaX', 'Intra-College Programming Contest', 'D-Block Lab 6108', 12),
    ('Quark', 'Quark Curtain Raiser', 'Main Auditorium', 30),
    ('Electronics and Robotics Club', 'Line Follower Showdown', 'Workshop, C-Block', 18),
    ('MuSoc', 'Open Mic Night', 'Amphitheatre', 6),
    ('SEDS Celestia', 'Perseid Observation Night', 'Sports Complex Ground', 9),
    ('Nirmaan', 'Blood Donation Drive', 'Students Activity Centre', 4),
    ('UniPhi', 'Waves Auditions', 'SAC Dance Room', 15),
    ('BITSkrieg', 'Capture The Flag Night', 'D-Block Lab 6109', 10),
    ('Literary and Debating Club', 'Parliamentary Debate Open', 'LTC 5104', 21),
    ('Fashion Club', 'Waves Runway Showcase', 'Main Auditorium', 25),
    ('Arts and Deco', 'Campus Mural Weekend', 'Library Lawns', 8),
    ('AlgoManiaX', 'Intro to Git and GitHub', 'D-Block Lab 6107', -18),
    ('Waves', 'Waves Pronite', 'Main Auditorium', -60),
    ('Drama Club', 'Street Play: Verdict', 'Library Lawns', -35),
    ('BITS Herald', 'Campus Journalism Workshop', 'LTC 5103', -12),
]


class Command(BaseCommand):
    help = 'Seeds the database with BITS Goa demo data.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Delete existing data before seeding.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['flush']:
            self.stdout.write('Flushing existing data...')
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
        events = self._seed_events(clubs, users)

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('BITS Goa demo data seeded.'))
        self.stdout.write(
            f'  {len(users)} students | {len(courses)} courses | '
            f'{len(hostels)} hostels | {len(clubs)} clubs | {len(events)} events'
        )
        self.stdout.write('')
        self.stdout.write(f'All accounts share the password "{DEFAULT_PASSWORD}":')
        self.stdout.write('  developer      : DEV001')
        self.stdout.write('  maintainer     : MAINT001')
        male = next(s for s in STUDENTS if s[3] == 'male')
        female = next(s for s in STUDENTS if s[3] == 'female')
        self.stdout.write(f'  male student   : {male[0]}  ({male[1]})')
        self.stdout.write(f'  female student : {female[0]}  ({female[1]})')

    def _get_or_create_user(self, id_no, name, email, user_type, gender=''):
        user = User.objects.filter(id_no=id_no).first()
        if user:
            return user
        extra = {'user_type': user_type, 'gender': gender}
        if user_type == 'developer':
            extra.update(is_staff=True, is_superuser=True)
        elif user_type == 'maintainer':
            extra['is_staff'] = True
        return User.objects.create_user(
            id_no=id_no, email=email, name=name, password=DEFAULT_PASSWORD, **extra
        )

    def _seed_users(self):
        self.stdout.write('Seeding users...')
        self._get_or_create_user(
            'DEV001', 'Dev Admin', 'dev@goa.bits-pilani.ac.in', 'developer')
        self._get_or_create_user(
            'MAINT001', 'Campus Maintainer', 'maintainer@goa.bits-pilani.ac.in', 'maintainer')
        return [
            self._get_or_create_user(id_no, name, email, 'user', gender)
            for id_no, name, email, gender in STUDENTS
        ]

    def _seed_courses(self, users):
        self.stdout.write('Seeding courses from the Sem 1 2026-27 CSIS allotment...')
        courses = []
        for course_id, name, instructor, course_type, cross_listed in COURSES:
            course, _ = Course.objects.get_or_create(
                course_id=course_id,
                defaults={
                    'course_name': name,
                    'instructor': instructor,
                    'course_type': course_type,
                    'cross_listed_as': cross_listed,
                },
            )
            courses.append(course)

        # Give every student a different slice so "My Courses" is per-user.
        # The first four are approved enrolments; the fifth is left pending so
        # there is always something in the admin approval queue.
        now = timezone.now()
        for index, user in enumerate(users):
            for offset in range(4):
                Enrollment.objects.get_or_create(
                    user=user, course=courses[(index * 3 + offset) % len(courses)],
                    defaults={'status': ApprovalStatus.APPROVED, 'decided_at': now})
            Enrollment.objects.get_or_create(
                user=user, course=courses[(index * 3 + 4) % len(courses)],
                defaults={'status': ApprovalStatus.PENDING})
        return courses

    def _seed_hostels(self, users):
        self.stdout.write('Seeding hostels (DH1-6, AH1-9, CH1-7)...')
        hostels = []
        for name in hostel_names():
            hostel, _ = Hostel.objects.get_or_create(
                hostel_name=name,
                defaults={
                    'location': CAMPUS,
                    'gender': 'girls' if name in GIRLS_HOSTELS else 'boys',
                },
            )
            Room.objects.bulk_create(
                [Room(hostel=hostel, room_number=str(101 + offset))
                 for offset in range(ROOMS_PER_HOSTEL)],
                ignore_conflicts=True,
            )
            hostels.append(hostel)

        by_gender = {
            'boys': [h for h in hostels if h.gender == 'boys'],
            'girls': [h for h in hostels if h.gender == 'girls'],
        }

        # House most students in a hostel matching their gender; leave the last
        # two unassigned so the "Assign Me" flow has something to act on.
        for index, user in enumerate(users[:-2]):
            pool = by_gender['girls' if user.gender == 'female' else 'boys']
            hostel = pool[index % len(pool)]
            room = hostel.rooms.order_by('room_number')[index % 5]
            if not Occupancy.objects.filter(occupant=user, to_date__isnull=True).exists():
                Occupancy.objects.create(
                    occupant=user, room=room,
                    from_date=date.today() - timedelta(days=120))
        return hostels

    def _seed_clubs(self, users):
        self.stdout.write('Seeding clubs...')
        clubs = []
        for name, club_type, description in CLUBS:
            club, _ = Club.objects.get_or_create(
                name=name, defaults={'type': club_type, 'description': description})
            clubs.append(club)

        now = timezone.now()
        approved = {'status': ApprovalStatus.APPROVED, 'decided_at': now}
        for index, club in enumerate(clubs):
            ClubMembership.objects.get_or_create(
                user=users[index % len(users)], club=club,
                defaults={'role': 'leader', **approved})
            for offset in range(1, 4):
                ClubMembership.objects.get_or_create(
                    user=users[(index + offset) % len(users)], club=club,
                    defaults={'role': 'member', **approved})
            # One outstanding join request per club, for the leader to decide on.
            ClubMembership.objects.get_or_create(
                user=users[(index + 5) % len(users)], club=club,
                defaults={'role': 'member', 'status': ApprovalStatus.PENDING})
        return clubs

    def _seed_events(self, clubs, users):
        self.stdout.write('Seeding events (past and upcoming)...')
        now = timezone.now()
        by_name = {club.name: club for club in clubs}
        events = []

        for club_name, name, venue, day_offset in EVENTS:
            club = by_name[club_name]
            if Event.objects.filter(club=club, name=name).exists():
                continue
            # Event creation rejects past dates, so past events are created in
            # the future and backdated with an UPDATE that skips validation.
            event = Event.objects.create(
                club=club,
                name=name,
                date_time=now + timedelta(days=abs(day_offset), hours=len(events)),
                location=venue,
                description=f'{name}, organised by {club.name} at {CAMPUS}.',
            )
            if day_offset < 0:
                Event.objects.filter(pk=event.pk).update(
                    date_time=now + timedelta(days=day_offset))
                event.refresh_from_db()
            events.append(event)

            for user in users[:5]:
                EventParticipation.objects.get_or_create(
                    user=user, event=event, defaults={'attended': day_offset < 0})
        return events
