import React from 'react';
import { Link as RouterLink } from 'react-router-dom';
import { Box, Typography, Container, Link } from '@mui/material';

const Footer = () => {
  return (
    <Box
      component="footer"
      sx={{
        py: 3,
        px: 2,
        mt: 'auto',
        backgroundColor: (theme) =>
          theme.palette.mode === 'light'
            ? theme.palette.grey[200]
            : theme.palette.grey[800],
      }}
    >
      <Container maxWidth="lg">
        <Typography variant="body1" color="text.secondary" align="center">
          &copy; {new Date().getFullYear()} Campus Sphere - Connect with your campus
        </Typography>
        {/* Only routes that actually exist. The former About / Privacy Policy /
            Terms of Service links all rendered the 404 page, and used raw hrefs
            that forced a full page reload. */}
        <Typography variant="body2" color="text.secondary" align="center">
          <Link color="inherit" component={RouterLink} to="/">
            Home
          </Link>{' | '}
          <Link color="inherit" component={RouterLink} to="/courses">
            Courses
          </Link>{' | '}
          <Link color="inherit" component={RouterLink} to="/clubs">
            Clubs
          </Link>{' | '}
          <Link color="inherit" component={RouterLink} to="/events">
            Events
          </Link>
        </Typography>
        <Typography 
          variant="body2" 
          color="text.secondary" 
          align="center" 
          sx={{ mt: 1 }}
        >
          Developed by: Swayam Lakhotia, Siddhant Kedia, Jayant Choudhary, Vraj Shah, Tejas Singh Sodhi, Arnav Adivi
        </Typography>
      </Container>
    </Box>
  );
};

export default Footer;