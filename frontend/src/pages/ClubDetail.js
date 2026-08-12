import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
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
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  AddCircle as AddCircleIcon,
  RemoveCircle as RemoveCircleIcon,
} from '@mui/icons-material';
import { useAuth } from '../context/AuthContext';
import clubService from '../services/club.service';

const ClubDetail = () => {
  // The route is /clubs/:clubName -- the Club primary key is its name.
  const { clubName } = useParams();
  const navigate = useNavigate();
  const { isAdmin } = useAuth();

  const [club, setClub] = useState(null);
  const [members, setMembers] = useState([]);
  const [isMember, setIsMember] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  // Dialog states
  const [openEditDialog, setOpenEditDialog] = useState(false);
  const [openDeleteDialog, setOpenDeleteDialog] = useState(false);
  const [openAddMemberDialog, setOpenAddMemberDialog] = useState(false);
  const [newMember, setNewMember] = useState('');
  const [editedClub, setEditedClub] = useState({ type: '', description: '' });

  const flashSuccess = (message) => {
    setSuccess(message);
    setTimeout(() => setSuccess(null), 3000);
  };

  const flashError = (message) => {
    setError(message);
    setTimeout(() => setError(null), 4000);
  };

  // ClubDetailSerializer returns `memberships`, each with a nested `user`.
  const extractMembers = (clubData) =>
    (clubData?.memberships || []).map((membership) => ({
      membershipId: membership.id,
      role: membership.role,
      joinedDate: membership.joined_date,
      ...membership.user,
    }));

  const loadClub = useCallback(async () => {
    const [clubResponse, myClubsResponse] = await Promise.all([
      clubService.getClubByName(clubName),
      clubService.getUserClubs(),
    ]);

    setClub(clubResponse.data);
    setMembers(extractMembers(clubResponse.data));

    // /club-memberships/my_clubs/ returns membership objects, not clubs.
    const joined = (myClubsResponse.data || []).map((m) => m.club?.name);
    setIsMember(joined.some((name) => name?.toLowerCase() === clubName.toLowerCase()));

    setEditedClub({
      type: clubResponse.data.type || '',
      description: clubResponse.data.description || '',
    });
  }, [clubName]);

  useEffect(() => {
    let active = true;
    const fetchData = async () => {
      try {
        await loadClub();
      } catch (err) {
        if (active) {
          console.error('Error fetching club details:', err);
          setError('Failed to load club details. Please try again later.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    fetchData();
    return () => {
      active = false;
    };
  }, [loadClub]);

  const refreshMembers = async () => {
    const response = await clubService.getClubByName(clubName);
    setClub(response.data);
    setMembers(extractMembers(response.data));
  };

  const handleJoin = async () => {
    try {
      await clubService.joinClub(clubName);
      setIsMember(true);
      await refreshMembers();
      flashSuccess('Successfully joined the club.');
    } catch (err) {
      console.error('Join failed:', err);
      flashError(err.response?.data?.detail || 'Failed to join the club. Please try again.');
    }
  };

  const handleLeave = async () => {
    try {
      await clubService.leaveClub(clubName);
      setIsMember(false);
      await refreshMembers();
      flashSuccess('Successfully left the club.');
    } catch (err) {
      console.error('Leave failed:', err);
      flashError(err.response?.data?.detail || 'Failed to leave the club. Please try again.');
    }
  };

  const handleUpdateClub = async () => {
    try {
      await clubService.updateClub(clubName, editedClub);
      await refreshMembers();
      setOpenEditDialog(false);
      flashSuccess('Club updated successfully.');
    } catch (err) {
      console.error('Club update failed:', err);
      flashError(err.response?.data?.detail || 'Failed to update club. Please try again.');
    }
  };

  const handleDeleteClub = async () => {
    try {
      await clubService.deleteClub(clubName);
      setSuccess('Club deleted successfully.');
      setTimeout(() => navigate('/clubs'), 1200);
    } catch (err) {
      console.error('Club deletion failed:', err);
      setOpenDeleteDialog(false);
      flashError(err.response?.data?.detail || 'Failed to delete club. Please try again.');
    }
  };

  const handleAddMember = async () => {
    try {
      await clubService.addMember(clubName, newMember.trim());
      await refreshMembers();
      setNewMember('');
      setOpenAddMemberDialog(false);
      flashSuccess('Member added successfully.');
    } catch (err) {
      console.error('Failed to add member:', err.response?.data || err);
      flashError(err.response?.data?.detail || 'Failed to add member.');
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="70vh">
        <CircularProgress />
      </Box>
    );
  }

  if (!club) {
    return (
      <Container maxWidth="md">
        <Paper sx={{ p: 4, textAlign: 'center', mt: 4 }}>
          <Typography variant="h5" gutterBottom>
            Club not found
          </Typography>
          {error && (
            <Alert severity="error" sx={{ mt: 2, textAlign: 'left' }}>
              {error}
            </Alert>
          )}
          <Button
            startIcon={<ArrowBackIcon />}
            variant="contained"
            onClick={() => navigate('/clubs')}
            sx={{ mt: 2 }}
          >
            Back to Clubs
          </Button>
        </Paper>
      </Container>
    );
  }

  return (
    <Container maxWidth="md">
      <Box sx={{ mb: 4 }}>
        <Button
          startIcon={<ArrowBackIcon />}
          onClick={() => navigate('/clubs')}
          sx={{ mb: 2 }}
        >
          Back to Clubs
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
                {club.name}
              </Typography>

              {club.type && (
                <Chip
                  label={club.type}
                  color="primary"
                  variant="outlined"
                  sx={{ mb: 2 }}
                />
              )}

              <Typography variant="body1" paragraph>
                {club.description || 'No description provided.'}
              </Typography>

              {isMember && (
                <Chip
                  label="You are a member of this club"
                  color="success"
                  variant="outlined"
                  sx={{ mt: 1 }}
                />
              )}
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
                    sx={{ mr: 1 }}
                  >
                    Delete
                  </Button>
                  <Button
                    variant="outlined"
                    color="primary"
                    startIcon={<AddCircleIcon />}
                    onClick={() => setOpenAddMemberDialog(true)}
                  >
                    Add Member
                  </Button>
                </>
              )}
            </Box>
          </Box>

          <Divider sx={{ my: 2 }} />

          <Box sx={{ mt: 3 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
              <Typography variant="h6" component="h2">
                Members ({members.length})
              </Typography>

              {isMember ? (
                <Button
                  variant="outlined"
                  color="error"
                  size="small"
                  startIcon={<RemoveCircleIcon />}
                  onClick={handleLeave}
                >
                  Leave Club
                </Button>
              ) : (
                <Button
                  variant="contained"
                  color="primary"
                  size="small"
                  startIcon={<AddCircleIcon />}
                  onClick={handleJoin}
                >
                  Join Club
                </Button>
              )}
            </Box>

            {members.length === 0 ? (
              <Typography variant="body1" color="text.secondary" sx={{ py: 2 }}>
                No members in this club yet.
              </Typography>
            ) : (
              <List>
                {members.map((member) => (
                  <React.Fragment key={member.membershipId}>
                    <ListItem
                      alignItems="flex-start"
                      secondaryAction={
                        member.role && member.role !== 'member' ? (
                          <Chip label={member.role} size="small" color="primary" />
                        ) : null
                      }
                    >
                      <ListItemAvatar>
                        <Avatar>
                          {(member.name || '?').charAt(0).toUpperCase()}
                        </Avatar>
                      </ListItemAvatar>
                      <ListItemText
                        primary={member.name}
                        secondary={
                          <>
                            <Typography
                              component="span"
                              variant="body2"
                              color="text.primary"
                            >
                              ID: {member.id_no}
                            </Typography>
                            {member.email && ` — ${member.email}`}
                          </>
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

      {/* Edit Club Dialog (Admin Only) */}
      <Dialog open={openEditDialog} onClose={() => setOpenEditDialog(false)} fullWidth maxWidth="sm">
        <DialogTitle>Edit {club.name}</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            Update the club details. The club name is its identifier and cannot be
            changed here.
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            id="type"
            label="Type"
            placeholder="Technical, Cultural, Sports..."
            type="text"
            fullWidth
            variant="outlined"
            value={editedClub.type}
            onChange={(e) => setEditedClub({ ...editedClub, type: e.target.value })}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            id="description"
            label="Description"
            type="text"
            fullWidth
            multiline
            rows={3}
            variant="outlined"
            value={editedClub.description}
            onChange={(e) => setEditedClub({ ...editedClub, description: e.target.value })}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenEditDialog(false)} color="primary">
            Cancel
          </Button>
          <Button
            onClick={handleUpdateClub}
            color="primary"
            variant="contained"
            disabled={!editedClub.type}
          >
            Update
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Club Dialog (Admin Only) */}
      <Dialog
        open={openDeleteDialog}
        onClose={() => setOpenDeleteDialog(false)}
      >
        <DialogTitle>Delete Club</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to delete this club? This action cannot be undone and will remove all memberships.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenDeleteDialog(false)} color="primary">
            Cancel
          </Button>
          <Button onClick={handleDeleteClub} color="error" variant="contained">
            Delete
          </Button>
        </DialogActions>
      </Dialog>

      {/* Add Member Dialog */}
      <Dialog open={openAddMemberDialog} onClose={() => setOpenAddMemberDialog(false)}>
        <DialogTitle>Add Member to Club</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            Enter the user identifier (ID number or email) you wish to add to this club:
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            id="new-member"
            label="User ID or Email"
            type="text"
            fullWidth
            variant="outlined"
            value={newMember}
            onChange={(e) => setNewMember(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenAddMemberDialog(false)} color="primary">
            Cancel
          </Button>
          <Button
            onClick={handleAddMember}
            color="primary"
            variant="contained"
            disabled={!newMember.trim()}
          >
            Add Member
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default ClubDetail;
