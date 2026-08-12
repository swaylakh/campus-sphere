import React, { useState, useEffect, useCallback } from 'react';
import {
  Container,
  Typography,
  Box,
  Paper,
  Button,
  Chip,
  Divider,
  CircularProgress,
  Alert,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Avatar,
  Tabs,
  Tab,
} from '@mui/material';
import {
  Check as CheckIcon,
  Close as CloseIcon,
  School as SchoolIcon,
  Groups as GroupsIcon,
} from '@mui/icons-material';
import { useAuth } from '../context/AuthContext';
import courseService from '../services/course.service';
import clubService from '../services/club.service';

/**
 * The approval queue.
 *
 * Course applications are decided by campus admins only. Club join requests
 * are decided by the club's leader or coordinator -- the API already scopes
 * /club-memberships/pending/ to the clubs the caller runs, so a leader sees
 * only their own club's requests while an admin sees everything.
 */
const Approvals = () => {
  const { isAdmin } = useAuth();

  const [tab, setTab] = useState(0);
  const [courseRequests, setCourseRequests] = useState([]);
  const [clubRequests, setClubRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const flash = (setter, message) => {
    setter(message);
    setTimeout(() => setter(null), 3000);
  };

  const load = useCallback(async () => {
    const requests = [];

    // Only admins may read the course queue; a club leader would get a 403.
    requests.push(
      isAdmin()
        ? courseService.getPendingEnrollments().catch(() => ({ data: [] }))
        : Promise.resolve({ data: [] })
    );
    requests.push(clubService.getPendingRequests().catch(() => ({ data: [] })));

    const [courses, clubs] = await Promise.all(requests);
    setCourseRequests(courses.data || []);
    setClubRequests(clubs.data || []);
  }, [isAdmin]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        await load();
      } catch (err) {
        if (active) {
          console.error('Failed to load approvals:', err);
          setError('Could not load the approval queue.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    run();
    return () => {
      active = false;
    };
  }, [load]);

  const decide = async (call, id, label) => {
    try {
      await call(id);
      await load();
      flash(setSuccess, label);
    } catch (err) {
      console.error('Decision failed:', err);
      flash(setError, err.response?.data?.detail || 'Could not record that decision.');
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="70vh">
        <CircularProgress />
      </Box>
    );
  }

  const renderRequests = (items, { emptyText, primary, secondary, onApprove, onReject }) => {
    if (items.length === 0) {
      return (
        <Typography variant="body1" color="text.secondary" sx={{ py: 3 }}>
          {emptyText}
        </Typography>
      );
    }

    return (
      <List>
        {items.map((item) => (
          <React.Fragment key={item.id}>
            <ListItem
              alignItems="flex-start"
              secondaryAction={
                <Box sx={{ display: 'flex', gap: 1 }}>
                  <Button
                    size="small"
                    variant="contained"
                    color="success"
                    startIcon={<CheckIcon />}
                    onClick={() => onApprove(item.id)}
                  >
                    Approve
                  </Button>
                  <Button
                    size="small"
                    variant="outlined"
                    color="error"
                    startIcon={<CloseIcon />}
                    onClick={() => onReject(item.id)}
                  >
                    Reject
                  </Button>
                </Box>
              }
            >
              <ListItemAvatar>
                <Avatar>{(item.user?.name || '?').charAt(0).toUpperCase()}</Avatar>
              </ListItemAvatar>
              <ListItemText primary={primary(item)} secondary={secondary(item)} />
            </ListItem>
            <Divider variant="inset" component="li" />
          </React.Fragment>
        ))}
      </List>
    );
  };

  return (
    <Container maxWidth="md">
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Approvals
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Review the applications waiting on you
        </Typography>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      {success && <Alert severity="success" sx={{ mb: 2 }}>{success}</Alert>}

      <Paper sx={{ p: 3, borderRadius: 2 }}>
        <Tabs value={tab} onChange={(e, value) => setTab(value)} sx={{ mb: 2 }}>
          {isAdmin() && (
            <Tab
              icon={<SchoolIcon />}
              iconPosition="start"
              label={
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  Courses
                  {courseRequests.length > 0 && (
                    <Chip size="small" color="warning" label={courseRequests.length} />
                  )}
                </Box>
              }
            />
          )}
          <Tab
            icon={<GroupsIcon />}
            iconPosition="start"
            label={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                Clubs
                {clubRequests.length > 0 && (
                  <Chip size="small" color="warning" label={clubRequests.length} />
                )}
              </Box>
            }
          />
        </Tabs>

        {isAdmin() && tab === 0 &&
          renderRequests(courseRequests, {
            emptyText: 'No course applications are waiting for a decision.',
            primary: (item) => `${item.user?.name} — ${item.course?.course_id}`,
            secondary: (item) =>
              `${item.course?.course_name}${item.user?.id_no ? ` · ${item.user.id_no}` : ''}`,
            onApprove: (id) => decide(courseService.approveEnrollment, id, 'Application approved.'),
            onReject: (id) => decide(courseService.rejectEnrollment, id, 'Application rejected.'),
          })}

        {(!isAdmin() || tab === 1) &&
          renderRequests(clubRequests, {
            emptyText: isAdmin()
              ? 'No club join requests are waiting for a decision.'
              : 'No join requests for the clubs you lead.',
            primary: (item) => `${item.user?.name} — ${item.club?.name}`,
            secondary: (item) => item.user?.id_no,
            onApprove: (id) => decide(clubService.approveMembership, id, 'Member approved.'),
            onReject: (id) => decide(clubService.rejectMembership, id, 'Request rejected.'),
          })}
      </Paper>
    </Container>
  );
};

export default Approvals;
