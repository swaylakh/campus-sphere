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
  Home as HomeIcon,
  Add as AddIcon,
  AddCircle as AddCircleIcon,
  RemoveCircle as RemoveCircleIcon,
} from '@mui/icons-material';
import { useAuth } from '../context/AuthContext';
import hostelService from '../services/hostel.service';

// A student may only be housed in a hostel matching their gender. The server
// enforces this too; the UI just avoids offering impossible actions.
const GENDER_FOR_USER = { male: 'boys', female: 'girls' };

const Hostels = () => {
  const { user, isAdmin } = useAuth();
  const [hostels, setHostels] = useState([]);
  const [assignedHostel, setAssignedHostel] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [openAddDialog, setOpenAddDialog] = useState(false);
  const [newHostel, setNewHostel] = useState({
    hostel_name: '',
    location: '',
    initial_rooms: 10,
    warden: '',
  });
  
  // Fetch hostels data. my_hostel returns 404 when the user has no room, which
  // is an expected state rather than an error -- this call used to be commented
  // out entirely, leaving assignedHostel permanently null and the "Your Hostel"
  // and "Leave Hostel" branches unreachable.
  const loadMyHostel = async () => {
    try {
      const response = await hostelService.getMyHostel();
      setAssignedHostel(response.data?.id ?? null);
      return response.data;
    } catch (err) {
      if (err.response?.status === 404) {
        setAssignedHostel(null);
        return null;
      }
      throw err;
    }
  };

  useEffect(() => {
    const fetchData = async () => {
      try {
        const allHostelsResponse = await hostelService.getAllHostels();
        setHostels(allHostelsResponse.data);
        await loadMyHostel();
      } catch (err) {
        console.error('Error fetching hostels:', err);
        setError('Failed to load hostels. Please try again later.');
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  const flashSuccess = (message) => {
    setSuccess(message);
    setTimeout(() => setSuccess(null), 3000);
  };

  const flashError = (message) => {
    setError(message);
    setTimeout(() => setError(null), 4000);
  };

  // Handle hostel assignment
  const handleAssign = async (hostelId) => {
    try {
      await hostelService.assignHostel(hostelId);
      await loadMyHostel();
      flashSuccess('Successfully assigned to hostel.');
    } catch (err) {
      console.error('Hostel assignment failed:', err);
      flashError(err.response?.data?.detail || 'Failed to assign hostel. Please try again.');
    }
  };

  // Handle hostel unassignment
  const handleUnassign = async (hostelId) => {
    try {
      await hostelService.unassignHostel(hostelId);
      await loadMyHostel();
      flashSuccess('Successfully unassigned from hostel.');
    } catch (err) {
      console.error('Hostel unassignment failed:', err);
      flashError(err.response?.data?.detail || 'Failed to unassign hostel. Please try again.');
    }
  };
  
  // Handle hostel creation (admin only)
  const handleCreateHostel = async () => {
    try {
      await hostelService.createHostel(newHostel);
      // Refresh hostel list
      const response = await hostelService.getAllHostels();
      setHostels(response.data);
      
      setSuccess('Hostel created successfully!');
      setOpenAddDialog(false);
      setNewHostel({ hostel_name: '', location: '', initial_rooms: 10, warden: '' });
      
      // Reset success message after 3 seconds
      setTimeout(() => {
        setSuccess(null);
      }, 3000);
    } catch (err) {
      console.error('Hostel creation failed:', err);
      setError(err.response?.data?.detail || 'Failed to create hostel. Please try again.');
      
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
  
  // Filter hostels based on search term
  const filteredHostels = hostels.filter(hostel => {
    const term = searchTerm.toLowerCase();
    return [hostel.hostel_name, hostel.location, hostel.warden]
      .some(field => (field || '').toLowerCase().includes(term));
  });

  // Check if user is assigned to a hostel
  const isAssigned = (hostelId) => assignedHostel === hostelId;

  // Admins act on behalf of others, so they are never blocked here.
  const requiredGender = GENDER_FOR_USER[user?.gender];
  const isEligible = (hostel) =>
    isAdmin() || !requiredGender || hostel.gender === requiredGender;
  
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
          Hostels
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Browse and manage your hostel assignments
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
            label="Search Hostels"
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
          
          {isAdmin() && (
            <Button
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={() => setOpenAddDialog(true)}
            >
              Add Hostel
            </Button>
          )}
        </Box>
      </Paper>
      
      {filteredHostels.length === 0 ? (
        <Paper sx={{ p: 4, textAlign: 'center' }}>
          <Typography variant="h6">No hostels found</Typography>
          <Typography variant="body2" color="text.secondary">
            Try adjusting your search criteria
          </Typography>
        </Paper>
      ) : (
        <Grid container spacing={3}>
          {filteredHostels.map((hostel) => (
            <Grid item xs={12} sm={6} md={4} key={hostel.id}>
              <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                <CardContent sx={{ flexGrow: 1 }}>
                  <Box display="flex" alignItems="center" mb={1}>
                    <HomeIcon color="primary" sx={{ mr: 1 }} />
                    <Typography variant="h6" component="h2">
                      {hostel.hostel_name}
                    </Typography>
                  </Box>
                  
                  <Typography variant="body1" gutterBottom>
                    Location: {hostel.location}
                  </Typography>
                  
                  <Divider sx={{ my: 1 }} />
                  
                  <Box display="flex" alignItems="center" mt={1} gap={1}>
                    <Chip
                      label={hostel.gender === 'girls' ? "Girls' hostel" : "Boys' hostel"}
                      size="small"
                      color={hostel.gender === 'girls' ? 'secondary' : 'primary'}
                    />
                    <Chip
                      label={`${hostel.total_rooms} rooms`}
                      size="small"
                      color="primary"
                      variant="outlined"
                    />
                  </Box>
                  
                  <Typography variant="body2" mt={1}>
                    Warden: {hostel.warden}
                  </Typography>
                  
                  {isAssigned(hostel.id) && (
                    <Chip
                      label="Your Hostel"
                      color="success"
                      size="small"
                      sx={{ mt: 1 }}
                    />
                  )}
                </CardContent>
                
                <CardActions>
                  <Button 
                    size="small" 
                    component={RouterLink} 
                    to={`/hostels/${hostel.id}`}
                  >
                    View Details
                  </Button>
                  
                  {isAssigned(hostel.id) ? (
                    <Button
                      size="small"
                      color="error"
                      startIcon={<RemoveCircleIcon />}
                      onClick={() => handleUnassign(hostel.id)}
                      sx={{ ml: 'auto' }}
                    >
                      Leave Hostel
                    </Button>
                  ) : isEligible(hostel) ? (
                    <Button
                      size="small"
                      color="primary"
                      startIcon={<AddCircleIcon />}
                      onClick={() => handleAssign(hostel.id)}
                      sx={{ ml: 'auto' }}
                    >
                      {assignedHostel ? 'Move Here' : 'Assign Me'}
                    </Button>
                  ) : null}
                </CardActions>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}
      
      {/* Add Hostel Dialog (Admin Only) */}
      <Dialog open={openAddDialog} onClose={() => setOpenAddDialog(false)}>
        <DialogTitle>Add New Hostel</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            Please enter the details for the new hostel:
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            id="hostel_name"
            label="Hostel Name"
            type="text"
            fullWidth
            variant="outlined"
            value={newHostel.hostel_name}
            onChange={(e) => setNewHostel({ ...newHostel, hostel_name: e.target.value })}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            id="location"
            label="Location"
            type="text"
            fullWidth
            variant="outlined"
            value={newHostel.location}
            onChange={(e) => setNewHostel({ ...newHostel, location: e.target.value })}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            id="initial_rooms"
            label="Rooms to create"
            helperText="Rooms are numbered from 101. You can add more later."
            type="number"
            fullWidth
            variant="outlined"
            value={newHostel.initial_rooms}
            onChange={(e) => setNewHostel({ ...newHostel, initial_rooms: parseInt(e.target.value, 10) || 0 })}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            id="warden"
            label="Warden Name"
            type="text"
            fullWidth
            variant="outlined"
            value={newHostel.warden}
            onChange={(e) => setNewHostel({ ...newHostel, warden: e.target.value })}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenAddDialog(false)} color="primary">
            Cancel
          </Button>
          <Button 
            onClick={handleCreateHostel} 
            color="primary"
            variant="contained"
            disabled={!newHostel.hostel_name || !newHostel.location}
          >
            Create
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default Hostels;