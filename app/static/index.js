function init() {
    const token = localStorage.getItem('access_token');
    if (token) {
      // Token exists, check its validity via an API endpoint if needed
      fetch('/auth/check-token', {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Accept': 'application/json'
        }
      })
        .then(response => {
          if (!response.ok) {
            throw new Error('Token verification failed');
          }
          goToDashboard();
        })
        .then(data => {
          // Token is valid, proceed with any necessary actions
          console.log('Token is valid:', data);
        })
        .catch(error => {
          console.error('Error verifying token:', error.message);
          
        });
    }
}

async function login() {
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;

    const response = await fetch('/auth/login', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: new URLSearchParams({
            'username': email,
            'password': password
        })
    });

    const data = await response.json();
    if (response.ok) {
        localStorage.setItem('access_token', data.access_token);
        goToDashboard();
    } else {
        console.error('Login failed:', data);
        alert('Login failed!');
    }
}

// Function to handle logouts
function logout() {
    localStorage.removeItem('access_token'); // Remove the token from localStorage
    window.location.href = '/logout'; // Redirect to the logout endpoint
}

// Ensure token is added to fetch requests
async function goToDashboard(queryParams = {}) {
    const token = localStorage.getItem('access_token');
    if (!token) {
        // Handle missing token, e.g., redirect to login
        window.location.href = '/login';
        return;
    }

    // Add the token to the query parameters
    queryParams.token = token;

    // Construct the URL path with query parameters
    const queryString = new URLSearchParams(queryParams).toString();
    const path = `/dashboard?${queryString}`;

    // Perform the navigation or fetch
    window.location.href = path; // Or use fetch() if you need to fetch data
}

async function goToPatientDetail(id) {
  const token = localStorage.getItem('access_token');
  if (!token) {
      // Handle missing token, e.g., redirect to login
      window.location.href = '/login';
      return;
  }

  const path = `/detailPatient?token=${token}&id=${id}`;

  // Perform the navigation or fetch
  window.location.href = path; // Or use fetch() if you need to fetch data
}

// Function to handle search onclick
async function handleSearchGasID() {
    goToDashboard({ gas_id: document.getElementById('searchGasID').value });
}

function handleSearchPatientName() {
    goToDashboard({ patient_name: document.getElementById('searchPatientName').value });
}
