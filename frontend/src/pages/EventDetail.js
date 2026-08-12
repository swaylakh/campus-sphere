import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate, Link as RouterLink } from 'react-router-dom';
import {
  Container,
  Typography,
  Box,
  Paper,
  Button,
  Chip,
  Avatar,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Divider,
  CircularProgress,
  Alert,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  TextField,
  Checkbox,
  FormControlLabel,
  Tooltip,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  AddCircle as AddCircleIcon,
  RemoveCircle as RemoveCircleIcon,
  CalendarMonth as CalendarIcon,
  LocationOn as LocationIcon,
  Groups as GroupsIcon,
} from '@mui/icons-material';
import { useAuth } from '../context/AuthContext';
import eventService from '../services/event.service';

// The API stores a single `date_time`; the edit form splits it into date and
// time inputs, mirroring the create form on the Events page.
const splitDateTime = (isoString) => {
  if (!isoString) return { date: '', time: '' };
  const dt = new Date(isoString);
  const pad = (n) => String(n).padStart(2, '0');
  return {
    date: `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}`,
    time: `${pad(dt.getHours())}:${pad(dt.getMinutes())}`,
  };
};

const formatDateTime = (isoString) => {
  if (!isoString) return 'Date not set';
  return new Date(isoString).toLocaleString(undefined, {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};

const EventDetail = () => {
  const { eventId } = useParams();
  const navigate = useNavigate();
  const { isAdmin } = useAuth();

  const [event, setEvent] = useState(null);
  const [participants, setParticipants] = useState([]);
  const [isRegistered, setIsRegistered] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const [openEditDialog, setOpenEditDialog] = useState(false);
  const [openDeleteDialog, setOpenDeleteDialog] = useState(false);
  const [editedEvent, setEditedEvent] = useState({
    name: '',
    description: '',
    location: '',
    date: '',
    time: '',
  });

  const flashSuccess = (message) => {
    setSuccess(message);
    setTimeout(() => setSuccess(null), 3000);
  };

  const flashError = (message) => {
    setError(message);
    setTimeout(() => setError(null), 4000);
  };

  const applyEvent = (data) => {
    setEvent(data);
    setParticipants(data.participants || []);
    const { date, time } = splitDateTime(data.date_time);
    setEditedEvent({
      name: data.name || '',
      description: data.description || '',
      location: data.location || '',
      date,
      time,
    });
  };

  const loadEvent = useCallback(async () => {
    const [eventResponse, myEventsResponse] = await Promise.all([
      eventService.getEventById(eventId),
      eventService.getMyEvents(),
    ]);
    applyEvent(eventResponse.data);

    // my_events returns participation objects with a nested `event`.
    const registeredIds = (myEventsResponse.data || []).map((p) => p.event?.id);
    setIsRegistered(registeredIds.includes(Number(eventId)));
  }, [eventId]);

  useEffect(() => {
    let active = true;
    const fetchData = async () => {
      try {
        await loadEvent();
      } catch (err) {
        if (active) {
          console.error('Error fetching event details:', err);
          setError('Failed to load event details. Please try again later.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    fetchData();
    return () => {
      active = false;
    };
  }, [loadEvent]);

  const refreshEvent = async () => {
    const response = await eventService.getEventById(eventId);
    applyEvent(response.data);
  };

  const handleRegister = async () => {
    try {
      await eventService.registerForEvent(eventId);
      setIsRegistered(true);
      await refreshEvent();
      flashSuccess('Successfully registered for the event.');
    } catch (err) {
      console.error('Registration failed:', err);
      flashError(err.response?.data?.detail || 'Failed to register for the event.');
    }
  };

  const handleUnregister = async () => {
    try {
      await eventService.unregisterFromEvent(eventId);
      setIsRegistered(false);
      await refreshEvent();
      flashSuccess('Successfully unregistered from the event.');
    } catch (err) {
      console.error('Unregistration failed:', err);
      flashError(err.response?.data?.detail || 'Failed to unregister from the event.');
    }
  };

  const handleUpdateEvent = async () => {
    try {
      const payload = {
        name: editedEvent.name,
        description: editedEvent.description,
        location: editedEvent.location,
      };
      if (editedEvent.date && editedEvent.time) {
        payload.date_time = new Date(`${editedEvent.date}T${editedEvent.time}`).toISOString();
      }
      await eventService.patchEvent(eventId, payload);
      await refreshEvent();
      setOpenEditDialog(false);
      flashSuccess('Event updated successfully.');
    } catch (err) {
      console.error('Event update failed:', err);
      const data = err.response?.data;
      flashError(data?.detail || data?.date_time?.[0] || 'Failed to update the event.');
    }
  };

  const handleDeleteEvent = async () => {
    try {
      await eventService.deleteEvent(eventId);
      setSuccess('Event deleted successfully.');
      setTimeout(() => navigate('/events'), 1200);
    } catch (err) {
      console.error('Event deletion failed:', err);
      setOpenDeleteDialog(false);
      flashError(err.response?.data?.detail || 'Failed to delete the event.');
    }
  };

  const handleToggleAttendance = async (participation) => {
    try {
      await eventService.setAttendance(participation.id, !participation.attended);
      await refreshEvent();
    } catch (err) {
      console.error('Failed to update attendance:', err);
      flashError(err.response?.data?.detail || 'Failed to update attendance.');
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="70vh">
        <CircularProgress />
      </Box>
    );
  }

  if (!event) {
    return (
      <Container maxWidth="md">
        <Paper sx={{ p: 4, textAlign: 'center', mt: 4 }}>
          <Typography variant="h5" gutterBottom>
            Event not found
          </Typography>
          {error && (
            <Alert severity="error" sx={{ mt: 2, textAlign: 'left' }}>
              {error}
            </Alert>
          )}
          <Button
            startIcon={<ArrowBackIcon />}
            variant="contained"
            onClick={() => navigate('/events')}
            sx={{ mt: 2 }}
          >
            Back to Events
          </Button>
        </Paper>
      </Container>
    );
  }

  const clubName = event.club_name || event.club?.name;

  return (
    <Container maxWidth="md">
      <Box sx={{ mb: 4 }}>
        <Button
          startIcon={<ArrowBackIcon />}
          onClick={() => navigate('/events')}
          sx={{ mb: 2 }}
        >
          Back to Events
        </Button>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {success && (
          <Alert severity="success" sx={{ mb: 2 }}>
            {success}
          </Alert>
        )}

        <Paper sx={{ p: 3, borderRadius: 2 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
            <Box>
              <Typography variant="h4" component="h1" gutterBottom>
                {event.name}
              </Typography>

              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mb: 2 }}>
                {clubName && (
                  <Chip
                    icon={<GroupsIcon />}
                    label={clubName}
                    color="primary"
                    variant="outlined"
                    component={RouterLink}
                    to={`/clubs/${encodeURIComponent(clubName)}`}
                    clickable
                  />
                )}
                {event.is_past && <Chip label="Past event" size="medium" />}
                {isRegistered && (
                  <Chip label="You are registered" color="success" variant="outlined" />
                )}
              </Box>

              <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                <CalendarIcon sx={{ mr: 1 }} color="action" />
                <Typography variant="body1">{formatDateTime(event.date_time)}</Typography>
              </Box>

              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <LocationIcon sx={{ mr: 1 }} color="action" />
                <Typography variant="body1">{event.location || 'Location not set'}</Typography>
              </Box>

              <Typography variant="body1" paragraph>
                {event.description || 'No description provided.'}
              </Typography>
            </Box>

            <Box>
              {isAdmin() && (
                <>
                  <Button
                    variant="outlined"
                    color="primary"
                    startIcon={<EditIcon />}
                    onClick={() => setOpenEditDialog(true)}
                    sx={{ mr: 1 }}
                  >
                    Edit
                  </Button>
                  <Button
                    variant="outlined"
                    color="error"
                    startIcon={<DeleteIcon />}
                    onClick={() => setOpenDeleteDialog(true)}
                  >
                    Delete
                  </Button>
                </>
              )}
            </Box>
          </Box>

          <Divider sx={{ my: 2 }} />

          <Box sx={{ mt: 3 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
              <Typography variant="h6" component="h2">
                Participants ({participants.length})
              </Typography>

              {event.is_past ? (
                <Tooltip title="This event has already taken place">
                  <span>
                    <Button variant="outlined" size="small" disabled>
                      Registration closed
                    </Button>
                  </span>
                </Tooltip>
              ) : isRegistered ? (
                <Button
                  variant="outlined"
                  color="error"
                  size="small"
                  startIcon={<RemoveCircleIcon />}
                  onClick={handleUnregister}
                >
                  Unregister
                </Button>
              ) : (
                <Button
                  variant="contained"
                  color="primary"
                  size="small"
                  startIcon={<AddCircleIcon />}
                  onClick={handleRegister}
                >
                  Register
                </Button>
              )}
            </Box>

            {participants.length === 0 ? (
              <Typography variant="body1" color="text.secondary" sx={{ py: 2 }}>
                Nobody has registered for this event yet.
              </Typography>
            ) : (
              <List>
                {participants.map((participation) => (
                  <React.Fragment key={participation.id}>
                    <ListItem
                      alignItems="flex-start"
                      secondaryAction={
                        isAdmin() ? (
                          <FormControlLabel
                            control={
                              <Checkbox
                                checked={Boolean(participation.attended)}
                                onChange={() => handleToggleAttendance(participation)}
                              />
                            }
                            label="Attended"
                          />
                        ) : participation.attended ? (
                          <Chip label="Attended" size="small" color="success" />
                        ) : null
                      }
                    >
                      <ListItemAvatar>
                        <Avatar>
                          {(participation.user?.name || '?').charAt(0).toUpperCase()}
                        </Avatar>
                      </ListItemAvatar>
                      <ListItemText
                        primary={participation.user?.name}
                        secondary={
                          <Typography component="span" variant="body2" color="text.primary">
                            ID: {participation.user?.id_no}
                          </Typography>
                        }
                      />
                    </ListItem>
                    <Divider variant="inset" component="li" />
                  </React.Fragment>
                ))}
              </List>
            )}
          </Box>
        </Paper>
      </Box>

      {/* Edit Event Dialog */}
      <Dialog open={openEditDialog} onClose={() => setOpenEditDialog(false)} fullWidth maxWidth="sm">
        <DialogTitle>Edit Event</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            Update the event details:
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            label="Event Name"
            fullWidth
            variant="outlined"
            value={editedEvent.name}
            onChange={(e) => setEditedEvent({ ...editedEvent, name: e.target.value })}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            label="Location"
            fullWidth
            variant="outlined"
            value={editedEvent.location}
            onChange={(e) => setEditedEvent({ ...editedEvent, location: e.target.value })}
            sx={{ mb: 2 }}
          />
          <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
            <TextField
              margin="dense"
              label="Date"
              type="date"
              fullWidth
              variant="outlined"
              InputLabelProps={{ shrink: true }}
              value={editedEvent.date}
              onChange={(e) => setEditedEvent({ ...editedEvent, date: e.target.value })}
            />
            <TextField
              margin="dense"
              label="Time"
              type="time"
              fullWidth
              variant="outlined"
              InputLabelProps={{ shrink: true }}
              value={editedEvent.time}
              onChange={(e) => setEditedEvent({ ...editedEvent, time: e.target.value })}
            />
          </Box>
          <TextField
            margin="dense"
            label="Description"
            fullWidth
            multiline
            rows={3}
            variant="outlined"
            value={editedEvent.description}
            onChange={(e) => setEditedEvent({ ...editedEvent, description: e.target.value })}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenEditDialog(false)} color="primary">
            Cancel
          </Button>
          <Button
            onClick={handleUpdateEvent}
            color="primary"
            variant="contained"
            disabled={!editedEvent.name || !editedEvent.location}
          >
            Update
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Event Dialog */}
      <Dialog open={openDeleteDialog} onClose={() => setOpenDeleteDialog(false)}>
        <DialogTitle>Delete Event</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to delete this event? This action cannot be undone
            and will remove all registrations.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenDeleteDialog(false)} color="primary">
            Cancel
          </Button>
          <Button onClick={handleDeleteEvent} color="error" variant="contained">
            Delete
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default EventDetail;
