// Dashboard JavaScript for Bilge Wellness Tracker

// Chart instances
let categoryChart = null;
let weeklyChart = null;

// Load category breakdown chart
function loadCategoryChart() {
    fetch('/api/category-breakdown')
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                renderCategoryChart(data.data);
            } else {
                console.error('Error loading category data:', data.message);
                renderEmptyCategoryChart();
            }
        })
        .catch(error => {
            console.error('Error loading category chart:', error);
            renderEmptyCategoryChart();
        });
}

// Load weekly trend chart
function loadWeeklyChart() {
    fetch('/api/daily-stats')
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                renderWeeklyChart(data.data);
            } else {
                console.error('Error loading weekly data:', data.message);
                renderEmptyWeeklyChart();
            }
        })
        .catch(error => {
            console.error('Error loading weekly chart:', error);
            renderEmptyWeeklyChart();
        });
}

// Render category breakdown pie chart
function renderCategoryChart(data) {
    const ctx = document.getElementById('categoryChart').getContext('2d');
    
    // Destroy existing chart if it exists
    if (categoryChart) {
        categoryChart.destroy();
    }
    
    if (data.length === 0) {
        renderEmptyCategoryChart();
        return;
    }
    
    const labels = data.map(item => item.label);
    const values = data.map(item => item.value / 3600); // Convert to hours
    const colors = data.map(item => item.color);
    
    categoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: values,
                backgroundColor: colors,
                borderWidth: 2,
                borderColor: '#343a40'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#ffffff',
                        padding: 15,
                        usePointStyle: true
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const hours = context.parsed;
                            const minutes = Math.round((hours % 1) * 60);
                            return `${context.label}: ${Math.floor(hours)}h ${minutes}m`;
                        }
                    }
                }
            }
        }
    });
}

// Render weekly trend line chart
function renderWeeklyChart(data) {
    const ctx = document.getElementById('weeklyChart').getContext('2d');
    
    // Destroy existing chart if it exists
    if (weeklyChart) {
        weeklyChart.destroy();
    }
    
    if (data.length === 0) {
        renderEmptyWeeklyChart();
        return;
    }
    
    const labels = data.map(item => {
        const date = new Date(item.date);
        return date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
    });
    
    const screenTimeData = data.map(item => item.total_screen_time / 3600);
    const workTimeData = data.map(item => item.work_time / 3600);
    const wellnessData = data.map(item => item.wellness_score / 10); // Scale down for chart
    
    weeklyChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Total Screen Time (hours)',
                    data: screenTimeData,
                    borderColor: '#0d6efd',
                    backgroundColor: 'rgba(13, 110, 253, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y'
                },
                {
                    label: 'Work Time (hours)',
                    data: workTimeData,
                    borderColor: '#20c997',
                    backgroundColor: 'rgba(32, 201, 151, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y'
                },
                {
                    label: 'Wellness Score (/10)',
                    data: wellnessData,
                    borderColor: '#fd7e14',
                    backgroundColor: 'rgba(253, 126, 20, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y1'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            scales: {
                x: {
                    ticks: {
                        color: '#ffffff'
                    },
                    grid: {
                        color: 'rgba(255, 255, 255, 0.1)'
                    }
                },
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    title: {
                        display: true,
                        text: 'Hours',
                        color: '#ffffff'
                    },
                    ticks: {
                        color: '#ffffff'
                    },
                    grid: {
                        color: 'rgba(255, 255, 255, 0.1)'
                    }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    title: {
                        display: true,
                        text: 'Wellness Score',
                        color: '#ffffff'
                    },
                    ticks: {
                        color: '#ffffff'
                    },
                    grid: {
                        drawOnChartArea: false,
                        color: 'rgba(255, 255, 255, 0.1)'
                    }
                }
            },
            plugins: {
                legend: {
                    labels: {
                        color: '#ffffff'
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (label) {
                                label += ': ';
                            }
                            
                            if (context.dataset.label.includes('Score')) {
                                label += Math.round(context.parsed.y * 10) + '/100';
                            } else {
                                const hours = context.parsed.y;
                                const minutes = Math.round((hours % 1) * 60);
                                label += `${Math.floor(hours)}h ${minutes}m`;
                            }
                            return label;
                        }
                    }
                }
            }
        }
    });
}

// Render empty category chart
function renderEmptyCategoryChart() {
    const ctx = document.getElementById('categoryChart').getContext('2d');
    
    if (categoryChart) {
        categoryChart.destroy();
    }
    
    categoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['No Data'],
            datasets: [{
                data: [1],
                backgroundColor: ['#6c757d'],
                borderWidth: 2,
                borderColor: '#343a40'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    enabled: false
                }
            }
        }
    });
    
    // Add text overlay
    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '16px Arial';
    ctx.fillStyle = '#6c757d';
    ctx.fillText('No activity data yet', ctx.canvas.width / 2, ctx.canvas.height / 2);
    ctx.restore();
}

// Render empty weekly chart
function renderEmptyWeeklyChart() {
    const ctx = document.getElementById('weeklyChart').getContext('2d');
    
    if (weeklyChart) {
        weeklyChart.destroy();
    }
    
    weeklyChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            datasets: [{
                label: 'Screen Time',
                data: [0, 0, 0, 0, 0, 0, 0],
                borderColor: '#6c757d',
                backgroundColor: 'rgba(108, 117, 125, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    ticks: {
                        color: '#ffffff'
                    },
                    grid: {
                        color: 'rgba(255, 255, 255, 0.1)'
                    }
                },
                y: {
                    ticks: {
                        color: '#ffffff'
                    },
                    grid: {
                        color: 'rgba(255, 255, 255, 0.1)'
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    enabled: false
                }
            }
        }
    });
}

// Refresh charts periodically
function startChartRefresh() {
    setInterval(() => {
        loadCategoryChart();
        loadWeeklyChart();
    }, 30000); // Refresh every 30 seconds
}

// Initialize chart refresh when page loads
document.addEventListener('DOMContentLoaded', function() {
    startChartRefresh();
});

// Utility functions
function formatDuration(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    
    if (hours > 0) {
        return `${hours}h ${minutes}m`;
    }
    return `${minutes}m`;
}

function formatTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleTimeString('en-US', { 
        hour: '2-digit', 
        minute: '2-digit',
        hour12: true
    });
}
