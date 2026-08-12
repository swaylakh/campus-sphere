import React, { useState, useEffect } from 'react';
import { Link as RouterLink } from 'react-router-dom';
import {
  Container,
  Typography,
  Grid,
  Card,
  CardContent,
  CardActions,
  Button,
  TextField,
  Box,
  Chip,
  Paper,
  InputAdornment,
  CircularProgress,
  Alert,
  Divider,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
} from '@mui/material';
import {
  Search as SearchIcon,
  Groups as GroupsIcon,
  Add as AddIcon,
  AddCircle as AddCircleIcon,
  RemoveCircle as RemoveCircleIcon,
} from '@mui/icons-material';
import { useAuth } from '../context/AuthContext';

import clubService from '../services/club.service';

const Clubs = () => {
  const { isAdmin, isDeveloper } = useAuth();
  // Staff accounts administer clubs rather than belonging to them.
  const canApply = !isAdmin();

  const [clubs, setClubs] = useState([]);
  // club name -> 'approved' | 'pending' | 'rejected'
  const [membership, setMembership] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [openAddDialog, setOpenAddDialog] = useState(false);
  const [newClub, setNewClub] = useState({
    club_name: '',
    description: '',
    category: '',
  });
  
  // Fetch clubs data
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [allClubsResponse, myClubsResponse] = await Promise.all([
          clubService.getAllClubs(),
          clubService.getUserClubs(),
        ]);
        
        // All clubs are returned with { name, type, description }
        setClubs(allClubsResponse.data);
        
        // /club-memberships/my_clubs/ returns MEMBERSHIP objects shaped
        // { id, club: { name, ... }, role, joined_date, status } -- not clubs.
        // Reading .name straight off them yielded undefined for every row, so
        // this map was always empty: no "Member" chip, and Leave was
        // unreachable. It also has to carry `status`, because a pending
        // application is not membership.
        const byClub = {};
        (myClubsResponse.data || []).forEach(m => {
          if (m.club?.name) byClub[m.club.name] = m.status;
        });
        setMembership(byClub);
      } catch (err) {
        console.error('Error fetching clubs:', err);
        setError('Failed to load clubs. Please try again later.');
      } finally {
        setLoading(false);
      }
    };
    
    fetchData();
  }, []);
  
  // Handle club joining
  const handleJoin = async (clubId) => {
    try {
      await clubService.joinClub(clubId);
      setMembership({ ...membership, [clubId]: 'pending' });
      setSuccess('Application submitted. A club leader will review it.');
      
      // Reset success message after 3 seconds
      setTimeout(() => {
        setSuccess(null);
      }, 3000);
    } catch (err) {
      console.error('Join failed:', err);
      setError(err.response?.data?.detail || 'Failed to join the club. Please try again.');
      
      // Reset error message after 3 seconds
      setTimeout(() => {
        setError(null);
      }, 3000);
    }
  };
  
  // Handle club leaving
  const handleLeave = async (clubId) => {
    try {
      const wasPending = isPending(clubId);
      await clubService.leaveClub(clubId);
      const next = { ...membership };
      delete next[clubId];
      setMembership(next);
      setSuccess(wasPending ? 'Application withdrawn.' : 'You have left the club.');
      
      // Reset success message after 3 seconds
      setTimeout(() => {
        setSuccess(null);
      }, 3000);
    } catch (err) {
      console.error('Leave failed:', err);
      setError(err.response?.data?.detail || 'Failed to leave the club. Please try again.');
      
      // Reset error message after 3 seconds
      setTimeout(() => {
        setError(null);
      }, 3000);
    }
  };
  
  // Handle club creation (admin only)
  const handleCreateClub = async () => {
    try {
      const clubData = {
        name: newClub.club_name,
        type: newClub.category,
        description: newClub.description,
      };
      await clubService.createClub(clubData);
      // Refresh club list
      const response = await clubService.getAllClubs();
      setClubs(response.data);
      
      setSuccess('Club created successfully!');
      setOpenAddDialog(false);
      setNewClub({ club_name: '', description: '', category: '' });
      
      // Reset success message after 3 seconds
      setTimeout(() => {
        setSuccess(null);
      }, 3000);
    } catch (err) {
      console.error('Club creation failed:', err.response?.data || err);
      setError(err.response?.data?.detail || 'Failed to create club. Please try again.');
      
      // Reset error message after 3 seconds
      setTimeout(() => {
        setError(null);
      }, 3000);
    }
  };
  
  // Handle search input change
  const handleSearchChange = (e) => {
    setSearchTerm(e.target.value);
  };
  
  // Filter clubs based on search term. The API returns { name, type, description }.
  const filteredClubs = clubs.filter(club => {
    const term = searchTerm.toLowerCase();
    return [club.name, club.description, club.type]
      .some(field => (field || '').toLowerCase().includes(term));
  });

  // Only an approved application makes you a member.
  const statusOf = (name) => (name ? membership[name] : undefined);
  const isMember = (name) => statusOf(name) === 'approved';
  const isPending = (name) => statusOf(name) === 'pending';
  
  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="70vh">
        <CircularProgress />
      </Box>
    );
  }
  
  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Clubs
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Join and explore campus clubs and organizations
        </Typography>
      </Box>
      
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
      <Paper sx={{ p: 2, mb: 3 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
          <TextField
            label="Search Clubs"
            variant="outlined"
            value={searchTerm}
            onChange={handleSearchChange}
            sx={{ minWidth: 300 }}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon />
                </InputAdornment>
              ),
            }}
          />
          {/* The catalogue belongs to developers; club leaders run their own club. */}
          {isDeveloper() && (
            <Button
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={() => setOpenAddDialog(true)}
            >
              Add Club
            </Button>
          )}
        </Box>
      </Paper>
      {filteredClubs.length === 0 ? (
        <Paper sx={{ p: 4, textAlign: 'center' }}>
          <Typography variant="h6">No clubs found</Typography>
          <Typography variant="body2" color="text.secondary">
            Try adjusting your search criteria
          </Typography>
        </Paper>
      ) : (
        <Grid container spacing={3}>
          {filteredClubs.map((club) => {
            // The Club primary key is its name.
            const clubId = club.name;
            return (
              <Grid item xs={12} sm={6} md={4} key={clubId}>
                <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                  <CardContent sx={{ flexGrow: 1 }}>
                    <Box display="flex" alignItems="center" mb={1}>
                      <GroupsIcon color="primary" sx={{ mr: 1 }} />
                      <Typography variant="h6" component="h2">
                        {clubId}
                      </Typography>
                    </Box>
                    
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      {club.description && club.description.length > 100
                        ? `${club.description.substring(0, 100)}...`
                        : club.description}
                    </Typography>
                    
                    <Divider sx={{ my: 1 }} />
                    
                    <Box display="flex" alignItems="center" mt={1}>
                      <Typography variant="body2" color="text.secondary">
                        Category:
                      </Typography>
                      <Chip
                        label={club.type || 'General'}
                        size="small" 
                        color="primary" 
                        variant="outlined"
                        sx={{ ml: 1 }}
                      />
                    </Box>
                    
                    {isMember(clubId) && (
                      <Chip label="Member" color="success" size="small" sx={{ mt: 1 }} />
                    )}
                    {isPending(clubId) && (
                      <Chip label="Application pending" color="warning" size="small" sx={{ mt: 1 }} />
                    )}
                    {statusOf(clubId) === 'rejected' && (
                      <Chip label="Application rejected" color="error" size="small" sx={{ mt: 1 }} />
                    )}
                  </CardContent>
                  
                  <CardActions>
                    <Button 
                      size="small" 
                      component={RouterLink} 
                      to={`/clubs/${encodeURIComponent(clubId)}`}  // encode the club name
                    >
                      View Details
                    </Button>
                    
                    {!canApply ? null : isMember(clubId) ? (
                      <Button
                        size="small"
                        color="error"
                        startIcon={<RemoveCircleIcon />}
                        onClick={() => handleLeave(clubId)}
                        sx={{ ml: 'auto' }}
                      >
                        Leave
                      </Button>
                    ) : isPending(clubId) ? (
                      <Button
                        size="small"
                        color="warning"
                        startIcon={<RemoveCircleIcon />}
                        onClick={() => handleLeave(clubId)}
                        sx={{ ml: 'auto' }}
                      >
                        Withdraw
                      </Button>
                    ) : (
                      <Button
                        size="small"
                        color="primary"
                        startIcon={<AddCircleIcon />}
                        onClick={() => handleJoin(clubId)}
                        sx={{ ml: 'auto' }}
                      >
                        Apply
                      </Button>
                    )}
                  </CardActions>
                </Card>
              </Grid>
            );
          })}
        </Grid>
      )}
      
      {/* Add Club Dialog (Admin Only) */}
      <Dialog open={openAddDialog} onClose={() => setOpenAddDialog(false)}>
        <DialogTitle>Add New Club</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            Please enter the details for the new club:
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            id="club_name"
            label="Club Name"
            type="text"
            fullWidth
            variant="outlined"
            value={newClub.club_name}
            onChange={(e) => setNewClub({ ...newClub, club_name: e.target.value })}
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
            value={newClub.description}
            onChange={(e) => setNewClub({ ...newClub, description: e.target.value })}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            id="category"
            label="Category"
            type="text"
            fullWidth
            variant="outlined"
            value={newClub.category}
            onChange={(e) => setNewClub({ ...newClub, category: e.target.value })}
            sx={{ mb: 2 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenAddDialog(false)} color="primary">
            Cancel
          </Button>
          <Button 
            onClick={handleCreateClub} 
            color="primary"
            variant="contained"
            disabled={!newClub.club_name || !newClub.description}
          >
            Create
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default Clubs;