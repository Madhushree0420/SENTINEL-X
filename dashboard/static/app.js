// SENTINEL-X Multi-Dashboard Interactive Command Controller
document.addEventListener('DOMContentLoaded', () => {
  
  // Camera Number Identifier Map
  const CAM_NUM_MAP = {
    'cam_office': 'CAM-01',
    'cam_park': 'CAM-02',
    'cam_parking': 'CAM-03',
    'cam_pedestrian': 'CAM-04',
    'cam_restaurant': 'CAM-05',
    'cam_road': 'CAM-06',
    'cam_shop': 'CAM-07',
    'cam_sidewalk': 'CAM-08'
  };

  // Centralized Internal-to-Display Camera ID Mapping (Presentation Layer)
  const CAM_DISPLAY_MAP = {
    'cam_blr_01': 'CAM-01',
    'cam_blr_02': 'CAM-02',
    'cam_blr_03': 'CAM-03',
    'cam_blr_04': 'CAM-04',
    'cam_blr_05': 'CAM-05',
    'cam_blr_06': 'CAM-06',
    'cam_blr_07': 'CAM-07',
    'cam_blr_08': 'CAM-08',
    'cam_office': 'CAM-01',
    'cam_park': 'CAM-02',
    'cam_parking': 'CAM-03',
    'cam_pedestrian': 'CAM-04',
    'cam_restaurant': 'CAM-05',
    'cam_road': 'CAM-06',
    'cam_shop': 'CAM-07',
    'cam_sidewalk': 'CAM-08',
    'blr-01': 'CAM-01',
    'blr-02': 'CAM-02',
    'blr-03': 'CAM-03',
    'blr-04': 'CAM-04',
    'blr-05': 'CAM-05',
    'blr-06': 'CAM-06',
    'blr-07': 'CAM-07',
    'blr-08': 'CAM-08'
  };

  const CAM_TO_MATRIX_ID = {
    'cam_blr_01': 'cam_office',
    'cam_blr_02': 'cam_park',
    'cam_blr_03': 'cam_parking',
    'cam_blr_04': 'cam_pedestrian',
    'cam_blr_05': 'cam_restaurant',
    'cam_blr_06': 'cam_road',
    'cam_blr_07': 'cam_shop',
    'cam_blr_08': 'cam_sidewalk',
    'CAM-01': 'cam_office',
    'CAM-02': 'cam_park',
    'CAM-03': 'cam_parking',
    'CAM-04': 'cam_pedestrian',
    'CAM-05': 'cam_restaurant',
    'CAM-06': 'cam_road',
    'CAM-07': 'cam_shop',
    'CAM-08': 'cam_sidewalk'
  };

  function formatCameraId(camId) {
    if (!camId) return 'CAM-01';
    const key = String(camId).trim().toLowerCase();
    if (CAM_DISPLAY_MAP[key]) return CAM_DISPLAY_MAP[key];
    const blrMatch = key.match(/^cam_blr_0?([1-8])$/);
    if (blrMatch) return `CAM-0${blrMatch[1]}`;
    return String(camId);
  }

  function formatCameraIdsInText(text) {
    if (!text) return '';
    return String(text)
      .replace(/\bcam_blr_0?([1-8])\b/gi, (_, d) => `CAM-0${d}`)
      .replace(/\bblr-0?([1-8])\b/gi, (_, d) => `CAM-0${d}`)
      .replace(/\b(cam_office|cam_park|cam_parking|cam_pedestrian|cam_restaurant|cam_road|cam_shop|cam_sidewalk)\b/gi, (m) => CAM_DISPLAY_MAP[m.toLowerCase()] || m);
  }

  function resolveMatrixCameraId(camId) {
    if (!camId) return 'cam_office';
    return CAM_TO_MATRIX_ID[camId] || CAM_TO_MATRIX_ID[String(camId).toLowerCase()] || camId;
  }

  // Camera & Area Master Data
  const camerasData = {
    'cam_office': {
      id: 'cam_office',
      cam_num: 'CAM-01',
      name: 'CAM-01 ATM',
      clean_name: 'ATM',
      category: 'ATM',
      zone: 'ATM',
      video: '/videos/Burglary001_x264A.mp4',
      threat_level: 'CRITICAL',
      risk_score: 88.5,
      active_persons: 2,
      anomaly: 'Restricted Area Breach & ATM Loitering',
      reason: 'High dwell time (18.4s) inside unauthorized ATM boundary + 4 sharp direction reversals. Subject loitering near ATM machine with zero clearance authorization.',
      factors: { dwell: 42, prox: 30, heading: 16, vel: 8, hist: 4 },
      target: 'Target P17 (Loitering)',
      hud: 'CAM-01 ATM'
    },
    'cam_park': {
      id: 'cam_park',
      cam_num: 'CAM-02',
      name: 'CAM-02 Ground Floor East-West Linkway',
      clean_name: 'Ground Floor East-West Linkway',
      category: 'Ground Floor East-West Linkway',
      zone: 'Ground Floor East-West Linkway',
      video: '/videos/Normal_Videos005_x264.mp4',
      threat_level: 'LOW',
      risk_score: 14.0,
      active_persons: 3,
      anomaly: 'Nominal Linkway Movement',
      reason: 'Pedestrians maintaining steady transit speed (42 px/s) along Ground Floor East-West Linkway with 0 perimeter breaches.',
      factors: { dwell: 5, prox: 2, heading: 4, vel: 3, hist: 0 },
      target: '3 Pedestrians (Nominal)',
      hud: 'CAM-02 Ground Floor East-West Linkway'
    },
    'cam_parking': {
      id: 'cam_parking',
      cam_num: 'CAM-03',
      name: 'CAM-03 Vertical Transit Hub',
      clean_name: 'Vertical Transit Hub',
      category: 'Vertical Transit Hub',
      zone: 'Vertical Transit Hub',
      video: '/videos/Stealing004_x264.mp4',
      threat_level: 'HIGH',
      risk_score: 76.0,
      active_persons: 2,
      anomaly: 'Transit Hub Loitering & Tampering',
      reason: 'Prolonged crouching dwell (< 15 px proximity) over 14.5s duration in Vertical Transit Hub stairwell corridor with rapid lateral surveillance scanning.',
      factors: { dwell: 35, prox: 25, heading: 20, vel: 12, hist: 8 },
      target: 'Target P4 (Transit Loiter)',
      hud: 'CAM-03 Vertical Transit Hub'
    },
    'cam_pedestrian': {
      id: 'cam_pedestrian',
      cam_num: 'CAM-04',
      name: 'CAM-04 Upper-floor corridor',
      clean_name: 'Upper-floor corridor',
      category: 'Upper-floor corridor',
      zone: 'Upper-floor corridor',
      video: '/videos/Normal_Videos043_x264.mp4',
      threat_level: 'LOW',
      risk_score: 18.5,
      active_persons: 5,
      anomaly: 'Upper-Floor Corridor Transit',
      reason: 'Uniform velocity distributions following designated Upper-floor corridor without dwell hotspots or pacing anomalies.',
      factors: { dwell: 8, prox: 4, heading: 4, vel: 2, hist: 0 },
      target: '5 Pedestrians (Transit)',
      hud: 'CAM-04 Upper-floor corridor'
    },
    'cam_restaurant': {
      id: 'cam_restaurant',
      cam_num: 'CAM-05',
      name: 'CAM-05 Perimeter Exit',
      clean_name: 'Perimeter Exit',
      category: 'Perimeter Exit',
      zone: 'Perimeter Exit',
      video: '/videos/Assault025_x264.mp4',
      threat_level: 'CRITICAL',
      risk_score: 91.0,
      active_persons: 3,
      anomaly: 'Perimeter Exit Altercation & Pursuit',
      reason: 'Person P22 observed running toward Perimeter Exit at high speed and engaging in physical altercation.',
      factors: { dwell: 8, prox: 18, heading: 34, vel: 35, hist: 5 },
      target: 'Target P22 (Perimeter Conflict)',
      hud: 'CAM-05 Perimeter Exit',
      reid_match: { person_id: 'P22', global_id: 'GID-22', last_seen_zone: 'CAM-04 Upper-floor corridor', last_seen_cam: 'cam_pedestrian', last_seen_time: '4 min ago', match_confidence: '94.2%', sightings: 2 },
      exit_routes: [
        { name: 'North Exit Portal', prob: 72, direction: 'North', eta: '8s', color: '#f43f5e', risk: 'HIGH' },
        { name: 'East Service Corridor', prob: 19, direction: 'East', eta: '15s', color: '#f59e0b', risk: 'MEDIUM' },
        { name: 'Escalator Down', prob: 9, direction: 'Down', eta: '22s', color: '#06b6d4', risk: 'LOW' }
      ]
    },
    'cam_road': {
      id: 'cam_road',
      cam_num: 'CAM-06',
      name: 'CAM-06 Upper-floor view',
      clean_name: 'Upper-floor view',
      category: 'Upper-floor view',
      zone: 'Upper-floor view',
      video: '/videos/RoadAccidents018_x264.mp4',
      threat_level: 'HIGH',
      risk_score: 72.0,
      active_persons: 1,
      anomaly: 'Upper-Floor Stoppage & Obstruction',
      reason: 'Abrupt deceleration to 0 px/s in Upper-floor view arterial corridor creating congestion and obstruction risk.',
      factors: { dwell: 25, prox: 30, heading: 15, vel: 25, hist: 5 },
      target: 'Lane Stoppage & Obstruction',
      hud: 'CAM-06 Upper-floor view'
    },
    'cam_shop': {
      id: 'cam_shop',
      cam_num: 'CAM-07',
      name: 'CAM-07 entry gate',
      clean_name: 'entry gate',
      category: 'entry gate',
      zone: 'entry gate',
      video: '/videos/Vandalism015_x264.mp4',
      threat_level: 'HIGH',
      risk_score: 78.5,
      active_persons: 2,
      anomaly: 'Entry Gate Vandalism & Unauthorized Access',
      reason: 'Extended loitering near facility entry gate with boundary tampering and rapid erratic motion detected.',
      factors: { dwell: 38, prox: 22, heading: 20, vel: 15, hist: 5 },
      target: 'Entry Gate Incident Detected',
      hud: 'CAM-07 entry gate'
    },
    'cam_sidewalk': {
      id: 'cam_sidewalk',
      cam_num: 'CAM-08',
      name: 'CAM-08 Pedestrians',
      clean_name: 'Pedestrians',
      category: 'Pedestrians',
      zone: 'Pedestrians',
      video: '/videos/Assault018_x264.mp4',
      threat_level: 'CRITICAL',
      risk_score: 82.0,
      active_persons: 2,
      anomaly: 'Aggressive Pedestrian Stalking & Interception',
      reason: 'Trajectory convergence angle < 15 degrees with matched acceleration tracking a single pedestrian.',
      factors: { dwell: 20, prox: 28, heading: 22, vel: 22, hist: 8 },
      target: 'Aggressive Stalking Vector',
      hud: 'CAM-08 Pedestrians'
    },
    'cam_highview': {
      id: 'cam_highview',
      name: 'Street Highview (Urban Rooftop)',
      category: 'Street Highview',
      zone: 'Zone I',
      video: '/videos/Arrest022_x264.mp4',
      threat_level: 'MEDIUM',
      risk_score: 58.0,
      active_persons: 3,
      anomaly: 'Perimeter Gathering & Police Action',
      reason: 'Multiple target convergence around stationary point with sustained perimeter containment.',
      factors: { dwell: 25, prox: 15, heading: 12, vel: 6, hist: 0 },
      target: 'Perimeter Containment',
      hud: 'Zone I | Rooftop'
    },
    'cam_train': {
      id: 'cam_train',
      name: 'Train (Transit Platform South)',
      category: 'Train',
      zone: 'Zone J',
      video: '/videos/Vandalism009_x264.mp4',
      threat_level: 'HIGH',
      risk_score: 74.0,
      active_persons: 2,
      anomaly: 'Platform Edge Trespassing & Spraying',
      reason: 'Crossing safety yellow line boundary into hazardous track perimeter with high stationary dwell.',
      factors: { dwell: 30, prox: 35, heading: 15, vel: 10, hist: 10 },
      target: 'Track Intrusion Warning',
      hud: 'Zone J | Platform'
    },
    'cam_highway': {
      id: 'cam_highway',
      name: 'Highway (Interstate 405)',
      category: 'Highway',
      zone: 'Zone K',
      video: '/videos/RoadAccidents027_x264.mp4',
      threat_level: 'MEDIUM',
      risk_score: 62.0,
      active_persons: 1,
      anomaly: 'Shoulder Breakdown & Speed Deviation',
      reason: 'A vehicle stopped on the highway shoulder at near-zero speed while traffic flows at 60+ px/s around it, creating a dangerous collision risk.',
      factors: { dwell: 20, prox: 25, heading: 10, vel: 35, hist: 10 },
      target: 'Shoulder Breakdown Hazard',
      hud: 'Zone K | Interstate',
      exit_routes: [
        { name: 'Highway On-Ramp (North)', prob: 60, direction: 'North', eta: '30s', color: '#f59e0b', risk: 'MEDIUM' },
        { name: 'Emergency Lane Exit', prob: 30, direction: 'West', eta: '45s', color: '#06b6d4', risk: 'LOW' },
        { name: 'U-Turn (Median Break)', prob: 10, direction: 'South', eta: '60s', color: '#64748b', risk: 'LOW' }
      ]
    }
  };

  // Add exit_routes to remaining cameras
  const defaultExitRoutes = {
    'cam_office': [
      { name: 'Main Lobby Exit (South)', prob: 65, direction: 'South', eta: '6s', color: '#f43f5e', risk: 'HIGH' },
      { name: 'Stairwell B (Emergency)', prob: 25, direction: 'West', eta: '12s', color: '#f59e0b', risk: 'MEDIUM' },
      { name: 'Server Room Corridor', prob: 10, direction: 'East', eta: '20s', color: '#06b6d4', risk: 'LOW' }
    ],
    'cam_park': [
      { name: 'North Gate (Street)', prob: 55, direction: 'North', eta: '10s', color: '#10b981', risk: 'LOW' },
      { name: 'East Pedestrian Path', prob: 35, direction: 'East', eta: '15s', color: '#06b6d4', risk: 'LOW' },
      { name: 'South Greenway Exit', prob: 10, direction: 'South', eta: '25s', color: '#64748b', risk: 'LOW' }
    ],
    'cam_parking': [
      { name: 'Vehicle Ramp (Exit B1)', prob: 70, direction: 'Up', eta: '8s', color: '#f43f5e', risk: 'HIGH' },
      { name: 'Stairwell Access (North)', prob: 20, direction: 'North', eta: '14s', color: '#f59e0b', risk: 'MEDIUM' },
      { name: 'Emergency Walkway', prob: 10, direction: 'East', eta: '22s', color: '#06b6d4', risk: 'LOW' }
    ],
    'cam_pedestrian': [
      { name: 'Main Street (West)', prob: 50, direction: 'West', eta: '5s', color: '#10b981', risk: 'LOW' },
      { name: 'Cross Junction (North)', prob: 35, direction: 'North', eta: '8s', color: '#06b6d4', risk: 'LOW' },
      { name: 'Side Alley (East)', prob: 15, direction: 'East', eta: '12s', color: '#64748b', risk: 'LOW' }
    ],
    'cam_road': [
      { name: 'Side Street (East)', prob: 60, direction: 'East', eta: '7s', color: '#f59e0b', risk: 'MEDIUM' },
      { name: 'Pedestrian Crosswalk', prob: 30, direction: 'North', eta: '12s', color: '#06b6d4', risk: 'LOW' },
      { name: 'U-Turn onto Road', prob: 10, direction: 'South', eta: '20s', color: '#64748b', risk: 'LOW' }
    ],
    'cam_shop': [
      { name: 'Main Store Exit', prob: 68, direction: 'West', eta: '5s', color: '#f43f5e', risk: 'HIGH' },
      { name: 'Fire Exit (Back)', prob: 22, direction: 'East', eta: '10s', color: '#f59e0b', risk: 'MEDIUM' },
      { name: 'Service Elevator', prob: 10, direction: 'Up', eta: '18s', color: '#06b6d4', risk: 'LOW' }
    ],
    'cam_sidewalk': [
      { name: 'Cross Street (North)', prob: 58, direction: 'North', eta: '6s', color: '#f43f5e', risk: 'HIGH' },
      { name: 'Alley (East Arterial)', prob: 30, direction: 'East', eta: '10s', color: '#f59e0b', risk: 'MEDIUM' },
      { name: 'Building Entrance (West)', prob: 12, direction: 'West', eta: '15s', color: '#06b6d4', risk: 'LOW' }
    ],
    'cam_highview': [
      { name: 'Street Level (South)', prob: 60, direction: 'South', eta: '15s', color: '#f59e0b', risk: 'MEDIUM' },
      { name: 'Adjacent Rooftop (East)', prob: 25, direction: 'East', eta: '20s', color: '#06b6d4', risk: 'LOW' },
      { name: 'Fire Escape Ladder', prob: 15, direction: 'Down', eta: '30s', color: '#64748b', risk: 'LOW' }
    ],
    'cam_train': [
      { name: 'Platform Exit (Turnstile)', prob: 62, direction: 'North', eta: '8s', color: '#f43f5e', risk: 'HIGH' },
      { name: 'Track Access (Unauthorized)', prob: 28, direction: 'East', eta: '12s', color: '#f59e0b', risk: 'MEDIUM' },
      { name: 'Connecting Platform B', prob: 10, direction: 'West', eta: '20s', color: '#06b6d4', risk: 'LOW' }
    ]
  };
  Object.keys(defaultExitRoutes).forEach(k => {
    if (camerasData[k] && !camerasData[k].exit_routes) camerasData[k].exit_routes = defaultExitRoutes[k];
  });

  // Plain-language XAI reason cards per camera
  const xaiPlainReasons = {
    'cam_office': [
      { icon: '⏱️', title: 'Stayed too long in a restricted area', detail: 'This person spent over 18 seconds inside the server vault zone — normal authorized staff pass through in under 5 seconds.' },
      { icon: '🔄', title: 'Kept walking back and forth', detail: 'The AI detected 4 sharp direction reversals (pacing loops), a pattern typical of someone waiting, monitoring, or planning.' },
      { icon: '🚫', title: 'No badge / access credentials detected', detail: 'No valid RFID badge signal was registered at the vault perimeter checkpoint during this person\'s presence.' },
      { icon: '📍', title: 'Entered a high-security zone', detail: 'The vault boundary is a restricted Zone A area. Any unregistered presence there auto-triggers a threat evaluation.' }
    ],
    'cam_restaurant': [
      { icon: '💨', title: 'Moved extremely fast (sprint-level speed)', detail: 'Person P22 accelerated to 135 px/s — roughly the speed of a running person — inside an indoor concourse where walking is normal.' },
      { icon: '🤜', title: 'Physical contact with another person detected', detail: 'The AI detected the bounding boxes of two people overlapping, which typically indicates a collision, push, or physical assault.' },
      { icon: '🔁', title: 'Erratic unpredictable movement', detail: 'The suspect changed direction 8 times in under 10 seconds, consistent with an aggressor chasing or cornering a victim.' },
      { icon: '📸', title: 'Same person spotted in another zone 4 min ago', detail: 'FAISS Re-ID matched this person to a sighting at Zone D (Mall Entrance), confirming cross-camera pursuit behavior.' }
    ],
    'cam_parking': [
      { icon: '🚗', title: 'Crouching near parked vehicles', detail: 'The person crouched at bumper-level for 14.5 seconds near 3 different vehicles — consistent with tampering or inspection.' },
      { icon: '👀', title: 'Repeatedly looking around (surveillance scanning)', detail: 'Head direction changed rapidly, a behaviour pattern the AI associates with checking if anyone is watching.' },
      { icon: '🔑', title: 'Proximity to vehicle doors', detail: 'Detected within 15 pixels of door handles on multiple vehicles, which triggers the vehicle tampering anomaly rule.' },
      { icon: '📋', title: 'Prior incidents recorded', detail: 'This person\'s global Re-ID profile has 8 flagged prior incidents across monitored zones.' }
    ],
    'cam_sidewalk': [
      { icon: '👣', title: 'Following another person (stalking trajectory)', detail: 'The suspect\'s path mirrors the victim\'s path with less than 15 degrees of angular difference — AI classifies this as pursuit/stalking.' },
      { icon: '⚡', title: 'Matched speed with the target', detail: 'The suspect maintained nearly identical velocity to the person ahead, rather than having their own independent movement pattern.' },
      { icon: '📏', title: 'Closing distance rapidly', detail: 'The gap between the two people shrank from 80px to under 20px over 12 seconds, indicating aggressive approach.' },
      { icon: '🔴', title: 'High-risk prior behavior', detail: 'This subject was flagged 8 times previously in other zones, raising their global threat baseline significantly.' }
    ]
  };
  // Default plain reasons for cameras without specific ones
  function getPlainReasons(camKey, camData) {
    if (xaiPlainReasons[camKey]) return xaiPlainReasons[camKey];
    const f = camData.factors;
    const reasons = [];
    if (f.dwell > 20) reasons.push({ icon: '⏱️', title: 'Spent too long in one area', detail: `Stayed for an unusual amount of time (${f.dwell}% of threat score). Normal pedestrian dwell time is under 5 seconds in this zone.` });
    if (f.prox > 15) reasons.push({ icon: '📍', title: 'Too close to a sensitive location', detail: 'Detected at abnormally close range to a restricted perimeter, vehicle, or access point.' });
    if (f.heading > 15) reasons.push({ icon: '🔄', title: 'Erratic or suspicious movement pattern', detail: 'Frequent direction changes or unusual pacing detected — not consistent with normal pedestrian flow.' });
    if (f.vel > 20) reasons.push({ icon: '💨', title: 'Moving at an unusual speed', detail: 'Either moving much faster than expected (panic/fleeing) or stopping abruptly without reason.' });
    if (f.hist > 0) reasons.push({ icon: '📋', title: 'Previous incidents on record', detail: `This subject\'s cross-camera profile includes ${f.hist} prior flagged incidents in other zones.` });
    return reasons;
  }

  // Guard Officers Master Data
  const guardsData = [
    { id: 'G-01', name: 'Officer Marcus Vance', zone: 'Office — CAM-01', status: 'ON_SCENE', statusClass: 'badge-danger', eta: 'Immediate', lat_long: '40.7128, -74.0060', battery: '94%', radio: 'CH-1' },
    { id: 'G-03', name: 'Officer David Rodriguez', zone: 'Restaurant — CAM-05', status: 'EN_ROUTE', statusClass: 'badge-warning', eta: '45 sec', lat_long: '40.7142, -74.0055', battery: '96%', radio: 'CH-2' },
    { id: 'G-02', name: 'Officer Sarah Chen', zone: 'Parking Lot — CAM-03', status: 'PATROLLING', statusClass: 'badge-primary', eta: '1.5 min', lat_long: '40.7135, -74.0072', battery: '88%', radio: 'CH-1' },
    { id: 'G-04', name: 'Officer Elena Rostova', zone: 'Sidewalk — CAM-08', status: 'AVAILABLE', statusClass: 'badge-success', eta: '2.0 min', lat_long: '40.7119, -74.0080', battery: '91%', radio: 'CH-2' },
    { id: 'G-05', name: 'Officer Tyrone Briggs', zone: 'Train (Patrol Zone)', status: 'AVAILABLE', statusClass: 'badge-success', eta: '3.0 min', lat_long: '40.7150, -74.0040', battery: '85%', radio: 'CH-3' }
  ];

  // Threat Alerts Master Data
  const alertsData = [
    { id: 'ALT-801', zone: 'CAM-05 Perimeter Exit', cam: 'CAM-05', type: 'PHYSICAL_VIOLENCE', sev: 'CRITICAL', sevClass: 'sev-critical', time: '10:22:15', risk: 92.0, reason: 'Sudden velocity acceleration spike (140 px/s) and combatant bounding box collisions.', desc: 'High-severity physical altercation detected at Perimeter Exit. Rapid response unit dispatched.' },
    { id: 'ALT-800', zone: 'CAM-01 ATM', cam: 'CAM-01', type: 'RESTRICTED_INTRUSION', sev: 'CRITICAL', sevClass: 'sev-critical', time: '10:14:18', risk: 88.5, reason: 'High dwell time (18.4s) in ATM perimeter with 4 sharp angular pacing reversals.', desc: 'Unidentified subject P17 loitering near ATM machine with zero clearance authorization.' },
    { id: 'ALT-799', zone: 'CAM-08 Pedestrians', cam: 'CAM-08', type: 'AGGRESSIVE_STALKING', sev: 'HIGH', sevClass: 'sev-high', time: '10:09:40', risk: 82.0, reason: 'Trajectory convergence angle < 15 deg with matching acceleration vectors.', desc: 'Subject actively stalking pedestrian on walkway with aggressive approach vector.' },
    { id: 'ALT-798', zone: 'CAM-07 entry gate', cam: 'CAM-07', type: 'ENTRY_VANDALISM', sev: 'HIGH', sevClass: 'sev-high', time: '10:04:12', risk: 78.5, reason: 'Extended loitering near facility entry gate with boundary tampering and rapid erratic motion detected.', desc: 'Vandalism / unauthorized tampering pattern verified at entry gate.' },
    { id: 'ALT-797', zone: 'CAM-03 Vertical Transit Hub', cam: 'CAM-03', type: 'TRANSIT_LOITERING', sev: 'MEDIUM', sevClass: 'sev-medium', time: '09:58:30', risk: 76.0, reason: 'Prolonged crouching dwell over 14.5s duration in Vertical Transit Hub corridor.', desc: 'Individual tampering and loitering in Vertical Transit Hub.' }
  ];

  // Audio Context Synthesizer for Real Audible Warnings
  let audioCtx = null;
  function playAcousticAlarm(duration = 1.2, freq = 880) {
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = 'sawtooth';
      osc.frequency.setValueAtTime(freq, audioCtx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(freq * 1.5, audioCtx.currentTime + duration * 0.5);
      osc.frequency.exponentialRampToValueAtTime(freq * 0.8, audioCtx.currentTime + duration);
      gain.gain.setValueAtTime(0.2, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + duration);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + duration);
    } catch (e) {
      console.log('Audio playback initialized on user interaction:', e);
    }
  }

  // Toast Notification System
  function showToast(title, message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
      <div class="toast-content">
        <div class="toast-title">${title}</div>
        <div class="toast-message">${message}</div>
      </div>
    `;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.animation = 'fadeOutToast 0.3s forwards';
      setTimeout(() => toast.remove(), 300);
    }, 4000);
  }

  // Clock
  function updateClock() {
    const clockEl = document.getElementById('system-clock');
    if (clockEl) {
      const now = new Date();
      clockEl.textContent = now.toTimeString().split(' ')[0] + ' UTC';
    }
  }
  setInterval(updateClock, 1000);
  updateClock();

  // ==========================================
  // 1. NAVIGATION TAB SWITCHING SYSTEM
  // ==========================================
  const navTabs = document.querySelectorAll('.nav-tab');
  const interfaceViews = document.querySelectorAll('.interface-view');

  function switchInterface(targetViewId) {
    navTabs.forEach(tab => {
      if (tab.dataset.view === targetViewId) tab.classList.add('active');
      else tab.classList.remove('active');
    });

    interfaceViews.forEach(view => {
      if (view.id === targetViewId) view.classList.add('active');
      else view.classList.remove('active');
    });

    if (targetViewId === 'view-xai') {
      renderXAI();
      drawXAIHeatmap();
    } else if (targetViewId === 'view-guards') {
      renderGuardsList();
    } else if (targetViewId === 'view-alerts') {
      renderAlertsList('ALL');
    }
  }

  navTabs.forEach(tab => {
    tab.addEventListener('click', (e) => {
      const viewId = e.currentTarget.dataset.view;
      switchInterface(viewId);
    });
  });

  // ==========================================
  // 2. TOP CAMERA SELECTOR DROPDOWN & MATRIX
  // ==========================================
  const camDropdown = document.getElementById('camera-select-dropdown');
  const gridContainer = document.getElementById('cameras-grid-container');
  const layoutBtns = document.querySelectorAll('.layout-btn');
  const allFeedCards = document.querySelectorAll('.cam-feed-card');

  function focusSingleCamera(camKey) {
    switchInterface('view-cameras');
    if (camDropdown) camDropdown.value = camKey;

    // Remove any existing focus panels
    const existingPanels = document.querySelectorAll('.focus-reid-panel, .focus-direction-bar');
    existingPanels.forEach(p => p.remove());

    if (camKey === 'all') {
      gridContainer.className = 'cameras-matrix-grid grid-8';
      allFeedCards.forEach(c => c.classList.remove('hidden'));
      layoutBtns.forEach(b => b.dataset.grid === '8' ? b.classList.add('active') : b.classList.remove('active'));
      showToast('Matrix View Active', 'Displaying all 8 synchronized edge feeds.', 'info');
    } else {
      gridContainer.className = 'cameras-matrix-grid grid-1';
      allFeedCards.forEach(card => {
        if (card.id === `card-${camKey}`) {
          card.classList.remove('hidden');
        } else {
          card.classList.add('hidden');
        }
      });
      layoutBtns.forEach(b => b.dataset.grid === '1' ? b.classList.add('active') : b.classList.remove('active'));
      const camObj = camerasData[camKey];
      if (camObj) {
        showToast('Camera Focused', `Expanded full-screen feed for ${camObj.name}.`, 'success');

        // Inject Direction Prediction Banner
        const routes = camObj.exit_routes || [];
        const topRoute = routes[0];
        if (topRoute) {
          const dirBar = document.createElement('div');
          dirBar.className = 'direction-prediction-bar focus-direction-bar';
          dirBar.innerHTML = `
            <span>🧭</span>
            <span class="dir-label">Most Probable Next Direction:</span>
            <span class="dir-value">→ ${topRoute.direction} — ${topRoute.name}</span>
            <span style="color:var(--text-muted); font-size:0.68rem;">${topRoute.prob}% probability</span>
            <span class="dir-eta">⏱ ETA ~${topRoute.eta}</span>
            <span class="badge ${topRoute.risk === 'HIGH' ? 'badge-danger' : topRoute.risk === 'MEDIUM' ? 'badge-warning' : 'badge-success'}" style="font-size:0.62rem;">${topRoute.risk} EXIT RISK</span>
          `;
          gridContainer.appendChild(dirBar);
        }

        // Inject Re-ID Panel if reid data exists
        if (camObj.reid_match) {
          const r = camObj.reid_match;
          const reidPanel = document.createElement('div');
          reidPanel.className = 'reid-panel focus-reid-panel';
          reidPanel.innerHTML = `
            <div class="reid-panel-header">
              🔍 Person Re-Identification (FAISS Cross-Camera Tracking) — Global ID: <span style="color:var(--rose-accent); font-family:var(--font-mono)">${r.global_id}</span>
              <span class="badge badge-danger" style="margin-left:auto;">${r.match_confidence} Match</span>
            </div>
            <div class="reid-sightings-grid">
              <div class="reid-sighting-card">
                <span class="reid-sighting-cam">📷 ${CAM_NUM_MAP[r.last_seen_cam] || r.last_seen_cam.toUpperCase()}</span>
                <span class="reid-sighting-zone">${r.last_seen_zone}</span>
                <span class="reid-sighting-time">⏱ ${r.last_seen_time}</span>
                <span class="reid-confidence">✓ Re-ID Confirmed</span>
              </div>
              <div class="reid-sighting-card current">
                <span class="reid-label">🔴 CURRENT LOCATION</span>
                <span class="reid-sighting-cam">📷 ${CAM_NUM_MAP[camKey] || camKey.toUpperCase()}</span>
                <span class="reid-sighting-zone">${camObj.zone} — ${camObj.name}</span>
                <span class="reid-sighting-time">⏱ Now</span>
                <span class="reid-confidence">LIVE TRACKING</span>
              </div>
              <div class="reid-sighting-card" style="border-color:var(--amber-accent); background:rgba(245,158,11,0.05)">
                <span class="reid-label">⚠ PREDICTED NEXT</span>
                <span class="reid-sighting-cam">${routes[0] ? routes[0].direction + ' Exit' : 'Unknown'}</span>
                <span class="reid-sighting-zone">${routes[0] ? routes[0].name : 'Analyzing...'}</span>
                <span class="reid-sighting-time">⏱ ETA ${routes[0] ? routes[0].eta : 'Unknown'}</span>
                <span class="reid-confidence" style="color:var(--amber-accent)">${routes[0] ? routes[0].prob + '% probability' : ''}</span>
              </div>
            </div>
          `;
          gridContainer.appendChild(reidPanel);
        } else if (camObj.threat_level === 'CRITICAL' || camObj.threat_level === 'HIGH') {
          // Generic Re-ID for high-threat cameras
          const reidPanel = document.createElement('div');
          reidPanel.className = 'reid-panel focus-reid-panel';
          reidPanel.innerHTML = `
            <div class="reid-panel-header">
              🔍 FAISS Cross-Camera Person Re-Identification — Zone ${camObj.zone}
              <span class="badge badge-warning" style="margin-left:auto;">Re-ID Active</span>
            </div>
            <div class="reid-sightings-grid">
              <div class="reid-sighting-card current">
                <span class="reid-label">🔴 CURRENT LOCATION</span>
                <span class="reid-sighting-cam">📷 ${CAM_NUM_MAP[camKey] || camKey.toUpperCase()}</span>
                <span class="reid-sighting-zone">${camObj.zone} — ${camObj.name}</span>
                <span class="reid-sighting-time">⏱ Now</span>
                <span class="reid-confidence">LIVE TRACKING</span>
              </div>
              <div class="reid-sighting-card" style="border-color:var(--amber-accent); background:rgba(245,158,11,0.05)">
                <span class="reid-label">⚠ PREDICTED NEXT</span>
                <span class="reid-sighting-cam">${routes[0] ? routes[0].direction + ' Exit' : 'Unknown'}</span>
                <span class="reid-sighting-zone">${routes[0] ? routes[0].name : 'Analyzing...'}</span>
                <span class="reid-sighting-time">⏱ ETA ${routes[0] ? routes[0].eta : 'Unknown'}</span>
                <span class="reid-confidence" style="color:var(--amber-accent)">${routes[0] ? routes[0].prob + '% probability' : ''}</span>
              </div>
              <div class="reid-sighting-card">
                <span class="reid-sighting-cam">📷 Scanning Cross-Zones...</span>
                <span class="reid-sighting-zone">Checking ${camObj.active_persons} Tracked Person${camObj.active_persons > 1 ? 's' : ''}</span>
                <span class="reid-sighting-time">⏱ Last scan: now</span>
                <span class="reid-confidence" style="color:var(--cyan-accent)">FAISS Index Active</span>
              </div>
            </div>
          `;
          gridContainer.appendChild(reidPanel);
        }
      }
    }
  }

  if (camDropdown) {
    camDropdown.addEventListener('change', (e) => {
      focusSingleCamera(e.target.value);
    });
  }

  layoutBtns.forEach(btn => {
    btn.addEventListener('click', (e) => {
      const g = e.currentTarget.dataset.grid;
      layoutBtns.forEach(b => b.classList.remove('active'));
      e.currentTarget.classList.add('active');

      if (g === '1') {
        const firstCam = camDropdown.value !== 'all' ? camDropdown.value : 'cam_office';
        focusSingleCamera(firstCam);
      } else {
        gridContainer.className = `cameras-matrix-grid grid-${g}`;
        allFeedCards.forEach((c, idx) => {
          if (idx < parseInt(g)) c.classList.remove('hidden');
          else c.classList.add('hidden');
        });
        if (camDropdown) camDropdown.value = 'all';
        showToast('Layout Switched', `Active grid mode: ${g}-Camera View.`, 'info');
      }
    });
  });

  // Action buttons on camera feed cards
  document.querySelectorAll('.btn-cam-focus').forEach(btn => {
    btn.addEventListener('click', (e) => {
      focusSingleCamera(e.currentTarget.dataset.cam);
    });
  });

  document.querySelectorAll('.btn-cam-xai').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const camKey = e.currentTarget.dataset.cam;
      const xaiSelect = document.getElementById('xai-area-select');
      if (xaiSelect) xaiSelect.value = camKey;
      switchInterface('view-xai');
      renderXAI(camKey);
      showToast('Reasonability Loaded', `Reasonability breakdown for ${camerasData[camKey].name}.`, 'info');
    });
  });

  document.querySelectorAll('.btn-cam-guard').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const camKey = e.currentTarget.dataset.cam;
      const camObj = camerasData[camKey];
      switchInterface('view-guards');
      const targetAreaSelect = document.getElementById('dispatch-target-area');
      if (targetAreaSelect && camObj) {
        targetAreaSelect.value = camObj.name;
      }
      showToast('Guard Dispatch Selected', `Ready to deploy unit to ${camObj.name}.`, 'info');
    });
  });

  document.querySelectorAll('.btn-cam-siren').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const camKey = e.currentTarget.dataset.cam;
      const camObj = camerasData[camKey];
      triggerZoneSiren(camObj ? camObj.zone : 'Zone A');
    });
  });

  // ==========================================
  // 3. EXPLAINABLE AI (XAI) DASHBOARD ENGINE
  // ==========================================
  const xaiAreaSelect = document.getElementById('xai-area-select');

  function renderXAI(overrideCamKey) {
    const selectedKey = overrideCamKey || (xaiAreaSelect ? xaiAreaSelect.value : 'cam_office');
    const data = camerasData[selectedKey] || camerasData['cam_office'];

    const gaugeVal = document.getElementById('xai-gauge-val');
    const gaugeCircle = document.getElementById('xai-gauge-circle');
    const badgeLevel = document.getElementById('xai-badge-level');
    const areaTitle = document.getElementById('xai-selected-area-title');
    const anomalyTitle = document.getElementById('xai-selected-anomaly');
    const reasonText = document.getElementById('xai-reason-text');

    if (gaugeVal) gaugeVal.textContent = data.risk_score.toFixed(1);
    if (areaTitle) areaTitle.textContent = data.name;
    if (anomalyTitle) anomalyTitle.textContent = `Anomaly: ${data.anomaly}`;
    if (reasonText) reasonText.textContent = data.reason;

    // Render plain-language AI reason cards
    const plainReasonsContainer = document.getElementById('xai-plain-reasons');
    if (plainReasonsContainer) {
      const reasons = getPlainReasons(selectedKey, data);
      plainReasonsContainer.innerHTML = reasons.map(r => `
        <div class="plain-reason-card">
          <span class="plain-reason-icon">${r.icon}</span>
          <div class="plain-reason-body">
            <div class="plain-reason-title">${r.title}</div>
            <div class="plain-reason-detail">${r.detail}</div>
          </div>
        </div>
      `).join('');
    }

    // Badge and gauge colors
    if (gaugeCircle && badgeLevel) {
      if (data.threat_level === 'CRITICAL') {
        gaugeCircle.style.borderColor = 'var(--rose-accent)';
        gaugeCircle.style.boxShadow = '0 0 16px var(--rose-glow)';
        badgeLevel.className = 'badge badge-danger';
        badgeLevel.textContent = `CRITICAL THREAT (${data.risk_score}%)`;
      } else if (data.threat_level === 'HIGH') {
        gaugeCircle.style.borderColor = 'var(--amber-accent)';
        gaugeCircle.style.boxShadow = '0 0 16px var(--amber-glow)';
        badgeLevel.className = 'badge badge-warning';
        badgeLevel.textContent = `HIGH ELEVATION (${data.risk_score}%)`;
      } else if (data.threat_level === 'MEDIUM') {
        gaugeCircle.style.borderColor = 'var(--cyan-accent)';
        gaugeCircle.style.boxShadow = '0 0 16px var(--cyan-glow)';
        badgeLevel.className = 'badge badge-primary';
        badgeLevel.textContent = `MODERATE RISK (${data.risk_score}%)`;
      } else {
        gaugeCircle.style.borderColor = 'var(--emerald-accent)';
        gaugeCircle.style.boxShadow = '0 0 16px rgba(16, 185, 129, 0.4)';
        badgeLevel.className = 'badge badge-success';
        badgeLevel.textContent = `NOMINAL BASELINE (${data.risk_score}%)`;
      }
    }

    // Factor Progress Bars
    const f = data.factors;
    document.getElementById('pct-dwell').textContent = `${f.dwell}% Contribution`;
    document.getElementById('bar-dwell').style.width = `${f.dwell}%`;

    document.getElementById('pct-prox').textContent = `${f.prox}% Contribution`;
    document.getElementById('bar-prox').style.width = `${f.prox}%`;

    document.getElementById('pct-heading').textContent = `${f.heading}% Contribution`;
    document.getElementById('bar-heading').style.width = `${f.heading}%`;

    document.getElementById('pct-vel').textContent = `${f.vel}% Contribution`;
    document.getElementById('bar-vel').style.width = `${f.vel}%`;

    document.getElementById('pct-hist').textContent = `${f.hist}% Contribution`;
    document.getElementById('bar-hist').style.width = `${f.hist}%`;

    drawXAIHeatmap(data);
  }

  if (xaiAreaSelect) {
    xaiAreaSelect.addEventListener('change', (e) => {
      renderXAI(e.target.value);
    });
  }

  // Draw Escape Routes Canvas & Exit Prediction
  function drawXAIHeatmap(camData) {
    const canvas = document.getElementById('canvas-xai-heatmap');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    canvas.width = canvas.parentElement.clientWidth || 380;
    canvas.height = canvas.parentElement.clientHeight || 165;
    const w = canvas.width;
    const h = canvas.height;

    // Light background
    ctx.fillStyle = '#f8fafc';
    ctx.fillRect(0, 0, w, h);

    // Floor plan grid
    ctx.strokeStyle = 'rgba(15, 23, 42, 0.08)';
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 30) { ctx.beginPath(); ctx.moveTo(x,0); ctx.lineTo(x,h); ctx.stroke(); }
    for (let y = 0; y < h; y += 30) { ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(w,y); ctx.stroke(); }

    const routes = camData && camData.exit_routes ? camData.exit_routes : [
      { name: 'Primary Exit', prob: 70, direction: 'North', eta: '8s', color: '#f43f5e' },
      { name: 'Secondary Exit', prob: 20, direction: 'East', eta: '15s', color: '#f59e0b' },
      { name: 'Alternate Exit', prob: 10, direction: 'West', eta: '25s', color: '#06b6d4' }
    ];

    // Subject current position
    const subjectX = w * 0.5;
    const subjectY = h * 0.58;

    // Direction vectors for each exit route
    const directionVec = {
      'North':  { dx: 0,   dy: -1  },
      'South':  { dx: 0,   dy:  1  },
      'East':   { dx: 1,   dy:  0  },
      'West':   { dx: -1,  dy:  0  },
      'Up':     { dx: 0.3, dy: -1  },
      'Down':   { dx: 0.3, dy:  1  }
    };

    // Draw route probability arcs
    routes.forEach((route, idx) => {
      const vec = directionVec[route.direction] || { dx: Math.cos(idx * 2.1), dy: Math.sin(idx * 2.1) };
      const len = 45 + route.prob * 0.45;
      const endX = subjectX + vec.dx * len;
      const endY = subjectY + vec.dy * len;

      // Route line
      ctx.strokeStyle = route.color;
      ctx.lineWidth = 2 + route.prob / 25;
      ctx.setLineDash([5, 4]);
      ctx.globalAlpha = 0.7 + route.prob / 200;
      ctx.beginPath();
      ctx.moveTo(subjectX, subjectY);
      ctx.lineTo(endX, endY);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;

      // Arrowhead
      const angle = Math.atan2(endY - subjectY, endX - subjectX);
      ctx.fillStyle = route.color;
      ctx.beginPath();
      ctx.moveTo(endX, endY);
      ctx.lineTo(endX - 9 * Math.cos(angle - 0.4), endY - 9 * Math.sin(angle - 0.4));
      ctx.lineTo(endX - 9 * Math.cos(angle + 0.4), endY - 9 * Math.sin(angle + 0.4));
      ctx.closePath();
      ctx.fill();

      // Probability bubble
      ctx.fillStyle = route.color;
      ctx.globalAlpha = 0.15;
      ctx.beginPath();
      ctx.arc(endX, endY, route.prob * 0.28, 0, Math.PI * 2);
      ctx.fill();
      ctx.globalAlpha = 1;

      // Label
      ctx.fillStyle = '#fff';
      ctx.font = 'bold 8.5px JetBrains Mono';
      const lx = endX + (vec.dx >= 0 ? 6 : -6);
      const anchor = vec.dx >= 0 ? 'left' : 'right';
      ctx.textAlign = anchor;
      ctx.fillText(`${route.direction} ${route.prob}%`, lx, endY - 4);
      ctx.fillStyle = route.color;
      ctx.font = '7.5px JetBrains Mono';
      ctx.fillText(`ETA ~${route.eta}`, lx, endY + 9);
    });

    // Subject node
    ctx.textAlign = 'center';
    const subGrad = ctx.createRadialGradient(subjectX, subjectY, 2, subjectX, subjectY, 14);
    subGrad.addColorStop(0, 'rgba(244,63,94,0.95)');
    subGrad.addColorStop(1, 'rgba(244,63,94,0)');
    ctx.fillStyle = subGrad;
    ctx.beginPath(); ctx.arc(subjectX, subjectY, 14, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.font = 'bold 9px Outfit';
    ctx.fillText('SUBJECT', subjectX, subjectY - 18);
    ctx.fillStyle = '#f43f5e';
    ctx.beginPath(); ctx.arc(subjectX, subjectY, 5, 0, Math.PI * 2); ctx.fill();

    // Populate exit routes list
    const exitList = document.getElementById('exit-routes-list');
    if (exitList) {
      exitList.innerHTML = routes.map((r, i) => `
        <div class="exit-route-item">
          <span class="exit-route-rank">#${i+1}</span>
          <span class="exit-route-name">${r.name}</span>
          <span class="exit-route-dir" style="color:${r.color}">${r.direction}</span>
          <div class="exit-route-bar-wrap"><div class="exit-route-bar" style="width:${r.prob}%;background:${r.color}"></div></div>
          <span class="exit-route-prob" style="color:${r.color}">${r.prob}%</span>
          <span class="exit-route-eta">ETA ${r.eta}</span>
          <span class="exit-route-risk badge ${r.risk === 'HIGH' ? 'badge-danger' : r.risk === 'MEDIUM' ? 'badge-warning' : 'badge-success'}">${r.risk}</span>
        </div>
      `).join('');
    }
  }

  // XAI Direct Action Buttons
  const btnXaiDispatch = document.getElementById('btn-xai-dispatch');
  const btnXaiSiren = document.getElementById('btn-xai-siren');

  if (btnXaiDispatch) {
    btnXaiDispatch.addEventListener('click', () => {
      const selectedKey = xaiAreaSelect ? xaiAreaSelect.value : 'cam_office';
      const camObj = camerasData[selectedKey];
      switchInterface('view-guards');
      const targetAreaSelect = document.getElementById('dispatch-target-area');
      if (targetAreaSelect && camObj) targetAreaSelect.value = `${camObj.category} (${camObj.zone})`;
      showToast('Dispatched from XAI', `Assigned rapid responder to ${camObj.name}.`, 'info');
    });
  }

  if (btnXaiSiren) {
    btnXaiSiren.addEventListener('click', () => {
      const selectedKey = xaiAreaSelect ? xaiAreaSelect.value : 'cam_office';
      const camObj = camerasData[selectedKey];
      triggerZoneSiren(camObj ? camObj.zone : 'Zone A');
    });
  }

  // ==========================================
  // 4. GUARD DISPATCH DASHBOARD ENGINE
  // ==========================================
  function renderGuardsList() {
    const container = document.getElementById('guard-cards-container');
    if (!container) return;
    container.innerHTML = '';

    guardsData.forEach(g => {
      const card = document.createElement('div');
      card.className = 'guard-card';
      card.innerHTML = `
        <div class="guard-main-info">
          <div style="display:flex; align-items:center; gap:8px;">
            <span class="guard-name">${g.name} (${g.id})</span>
            <span class="badge ${g.statusClass}">${g.status}</span>
          </div>
          <span class="guard-zone">📍 Assigned: ${g.zone}</span>
          <div class="guard-meta">
            <span>⏱ ETA: <strong>${g.eta}</strong></span>
            <span>🔋 Batt: ${g.battery}</span>
            <span>📻 Radio: ${g.radio}</span>
          </div>
        </div>
        <button class="btn btn-cyan btn-xs btn-dispatch-single" data-guard="${g.id}" data-name="${g.name}">
          Direct Order
        </button>
      `;
      card.querySelector('.btn-dispatch-single').addEventListener('click', () => {
        const select = document.getElementById('dispatch-guard-select');
        if (select) select.value = g.id;
        showToast('Officer Selected', `${g.name} assigned in dispatch form.`, 'info');
      });
      container.appendChild(card);
    });
  }

  const guardForm = document.getElementById('guard-dispatch-form');
  if (guardForm) {
    guardForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const guardId = document.getElementById('dispatch-guard-select').value;
      const targetArea = document.getElementById('dispatch-target-area').value;
      const actionType = document.getElementById('dispatch-action-type').value;
      const instruction = document.getElementById('dispatch-instruction-text').value;

      playAcousticAlarm(0.4, 600);

      // Call Backend REST API
      fetch('/api/v1/dispatch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action_type: actionType,
          target_zone: targetArea,
          person_id: 'P17',
          instruction: instruction,
          guard_id: guardId
        })
      }).then(res => res.json()).catch(() => {});

      // Add to Log Feed
      const logFeed = document.getElementById('dispatch-log-feed');
      if (logFeed) {
        const entry = document.createElement('div');
        entry.className = 'log-entry';
        const nowStr = new Date().toTimeString().split(' ')[0];
        entry.innerHTML = `<span class="log-time">${nowStr}</span><span class="log-msg"><strong>[CMD -> ${guardId}]</strong> ${actionType} at ${targetArea}. Directive Transmitted.</span>`;
        logFeed.prepend(entry);
      }

      showToast('TACTICAL DISPATCH TRANSMITTED', `Directive sent to ${guardId} for ${targetArea}. Radio order acknowledged.`, 'danger');
    });
  }

  // ==========================================
  // 5. ALERT MESSAGES DASHBOARD ENGINE
  // ==========================================
  function renderAlertsList(filterSev = 'ALL') {
    const list = document.getElementById('alerts-full-list');
    if (!list) return;
    list.innerHTML = '';

    const filtered = filterSev === 'ALL' ? alertsData : alertsData.filter(a => a.sev === filterSev);

    filtered.forEach(a => {
      const card = document.createElement('div');
      card.className = `alert-card-full ${a.sevClass}`;
      card.innerHTML = `
        <div class="alert-top-row">
          <div class="alert-badge-group">
            <span class="badge ${a.sev === 'CRITICAL' ? 'badge-danger' : (a.sev === 'HIGH' ? 'badge-warning' : 'badge-primary')}">${a.sev}</span>
            <span style="font-weight:700; font-size:0.85rem; color:var(--text-primary);">${a.type}</span>
            <span style="color:var(--text-muted); font-size:0.75rem;">• ${a.zone} (${a.cam})</span>
          </div>
          <span style="font-family:var(--font-mono); font-size:0.75rem; color:var(--cyan-accent);">${a.time} UTC</span>
        </div>
        <p class="alert-desc">${a.desc}</p>
        <div class="alert-xai-reason">🧠 Root Cause: ${a.reason}</div>
        <div class="alert-footer-actions">
          <span style="font-size:0.72rem; color:var(--text-muted);">Empirical Threat Score: <strong style="color:var(--rose-accent);">${a.risk}/100</strong></span>
          <div style="display:flex; gap:8px;">
            <button class="btn btn-outline btn-xs btn-alert-xai" data-cam="${a.cam.toLowerCase().replace('-', '_')}">Inspect XAI Reason</button>
            <button class="btn btn-rose btn-xs btn-alert-dispatch" data-zone="${a.zone}">Dispatch Intercept</button>
          </div>
        </div>
      `;

      card.querySelector('.btn-alert-xai').addEventListener('click', (e) => {
        const cKey = e.currentTarget.dataset.cam;
        switchInterface('view-xai');
        renderXAI(cKey);
      });

      card.querySelector('.btn-alert-dispatch').addEventListener('click', (e) => {
        const zone = e.currentTarget.dataset.zone;
        switchInterface('view-guards');
        const targetSelect = document.getElementById('dispatch-target-area');
        if (targetSelect) targetSelect.value = zone;
      });

      list.appendChild(card);
    });
  }

  const alertFilterBtns = document.querySelectorAll('.alert-filter-btn');
  alertFilterBtns.forEach(btn => {
    btn.addEventListener('click', (e) => {
      alertFilterBtns.forEach(b => b.classList.remove('active'));
      e.currentTarget.classList.add('active');
      renderAlertsList(e.currentTarget.dataset.sev);
    });
  });

  // ==========================================
  // 6. SIREN RELAYS & IOT HARDWARE ENGINE
  // ==========================================
  const zoneToCardMap = {
    'zone a': 'siren-office',
    'office': 'siren-office',
    'vault': 'siren-office',
    'zone e': 'siren-restaurant',
    'restaurant': 'siren-restaurant',
    'indoor mall': 'siren-restaurant',
    'patio': 'siren-restaurant',
    'zone c': 'siren-parking',
    'parking': 'siren-parking',
    'sub-level': 'siren-parking',
    'zone j': 'siren-train',
    'train': 'siren-train',
    'platform': 'siren-train',
    'zone h': 'siren-sidewalk',
    'sidewalk': 'siren-sidewalk',
    'zone k': 'siren-highway',
    'highway': 'siren-highway'
  };

  function activateSirenCard(card, durationSec = 30) {
    if (!card) return;
    card.classList.add('siren-active');
    const badge = card.querySelector('.siren-state-badge');
    if (badge) {
      badge.className = 'siren-state-badge badge-active-siren';
      badge.textContent = 'SIREN ACTIVE (130dB)';
    }
    if (card._sirenTimeout) {
      clearTimeout(card._sirenTimeout);
    }
    card._sirenTimeout = setTimeout(() => {
      deactivateSirenCard(card);
    }, durationSec * 1000);
  }

  function deactivateSirenCard(card) {
    if (!card) return;
    card.classList.remove('siren-active');
    const badge = card.querySelector('.siren-state-badge');
    if (badge) {
      badge.className = 'siren-state-badge badge-standby';
      badge.textContent = 'STANDBY';
    }
    if (card._sirenTimeout) {
      clearTimeout(card._sirenTimeout);
      card._sirenTimeout = null;
    }
  }

  function triggerZoneSiren(zoneName, targetCard = null) {
    playAcousticAlarm(1.5, 960);

    // Call REST endpoint
    fetch('/api/v1/siren/trigger', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        zone_id: zoneName,
        siren_mode: 'AUDIBLE_OPTICAL',
        duration_seconds: 30
      })
    }).then(res => res.json()).catch(() => {});

    // isAll is only true for the master facility siren, never when a specific card or 'Indoor Mall' is triggered
    const isAll = !targetCard && (!zoneName || zoneName.trim().toUpperCase() === 'ALL FACILITY ZONES' || /\bALL\b/i.test(zoneName));

    if (isAll) {
      document.querySelectorAll('.siren-card').forEach(c => activateSirenCard(c, 30));
      showToast('🔊 ALL FACILITY SIRENS ACTIVE', 'Emergency Lockdown: All facility relays pulsed at 130dB for 30s.', 'danger');
    } else {
      let card = targetCard;
      if (!card && zoneName) {
        const lower = zoneName.toLowerCase();
        for (const [key, id] of Object.entries(zoneToCardMap)) {
          if (lower.includes(key)) {
            card = document.getElementById(id);
            break;
          }
        }
      }
      if (card) {
        activateSirenCard(card, 30);
      }
      showToast('🔊 PHYSICAL SIREN ACTIVATED', `IoT Closed-Circuit Relay pulsed in ${zoneName.toUpperCase()}. 130dB acoustic alarm active for 30s.`, 'danger');
    }
  }

  document.querySelectorAll('.btn-trigger-siren-zone').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const card = e.currentTarget.closest('.siren-card');
      const zoneName = e.currentTarget.dataset.zone || card?.querySelector('.siren-zone-tag')?.textContent || 'Zone';
      triggerZoneSiren(zoneName, card);
    });
  });

  const btnMasterSiren = document.getElementById('btn-master-siren-all');
  if (btnMasterSiren) {
    btnMasterSiren.addEventListener('click', () => {
      triggerZoneSiren('ALL FACILITY ZONES');
    });
  }

  const btnSilenceSirens = document.getElementById('btn-silence-sirens');
  if (btnSilenceSirens) {
    btnSilenceSirens.addEventListener('click', () => {
      document.querySelectorAll('.siren-card').forEach(card => deactivateSirenCard(card));
      showToast('Sirens Silenced', 'All active IoT hardware relays returned to standby state.', 'success');
    });
  }

  // ==========================================
  // 7. AUDIT BRIEFING MODAL
  // ==========================================
  const modal = document.getElementById('modal-backdrop');
  const btnExportReport = document.getElementById('btn-export-report');
  const modalCloseBtn = document.getElementById('modal-close-btn');
  const modalDismissBtn = document.getElementById('modal-dismiss-btn');
  const modalCopyBtn = document.getElementById('modal-copy-btn');

  if (btnExportReport && modal) {
    btnExportReport.addEventListener('click', () => {
      document.getElementById('modal-body-content').innerHTML = `
        <h2>🚨 Security Incident Briefing: INC-2026-XAI</h2>
        <p><strong>System Status:</strong> SENTINEL-X Contextual Behavioral Threat Assessment</p>
        <p><strong>Total Monitored Areas:</strong> 11 Locations (Office, Park, Parking Lot, Pedestrian Street, Restaurant, Road, Shop, Sidewalk, Street Highview, Train, Highway)</p>
        <hr style="margin: 12px 0; border: 0; border-top: 1px solid rgba(255,255,255,0.1);">
        <h3>Active Critical Incidents</h3>
        <table style="width:100%; border-collapse:collapse; margin:10px 0; font-size:0.75rem;">
          <tr style="background:rgba(255,255,255,0.05); color:var(--cyan-accent);"><th style="padding:6px; border:1px solid var(--border-subtle);">Area</th><th style="padding:6px; border:1px solid var(--border-subtle);">Anomaly</th><th style="padding:6px; border:1px solid var(--border-subtle);">Threat</th><th style="padding:6px; border:1px solid var(--border-subtle);">XAI Reason</th></tr>
          <tr><td style="padding:6px; border:1px solid var(--border-subtle);">Restaurant</td><td style="padding:6px; border:1px solid var(--border-subtle);">Physical Violence</td><td style="padding:6px; border:1px solid var(--border-subtle); color:var(--rose-accent);">92.0%</td><td style="padding:6px; border:1px solid var(--border-subtle);">Velocity Spike (140 px/s) + Bounding Box Clash</td></tr>
          <tr><td style="padding:6px; border:1px solid var(--border-subtle);">Office Vault</td><td style="padding:6px; border:1px solid var(--border-subtle);">Vault Intrusion</td><td style="padding:6px; border:1px solid var(--border-subtle); color:var(--rose-accent);">88.5%</td><td style="padding:6px; border:1px solid var(--border-subtle);">18.4s Dwell + Erratic Pacing Loops</td></tr>
        </table>
        <h3>Directives Logged</h3>
        <ul>
          <li>Officer Marcus Vance deployed on-scene at Office Vault.</li>
          <li>Officer David Rodriguez en-route to Restaurant Patio.</li>
          <li>IoT siren relays primed across Zone A & E.</li>
        </ul>
      `;
      modal.classList.add('active');
    });
  }

  if (modalCloseBtn) modalCloseBtn.addEventListener('click', () => modal.classList.remove('active'));
  if (modalDismissBtn) modalDismissBtn.addEventListener('click', () => modal.classList.remove('active'));
  if (modalCopyBtn) {
    modalCopyBtn.addEventListener('click', () => {
      navigator.clipboard.writeText(JSON.stringify(alertsData, null, 2));
      showToast('Copied to Clipboard', 'Full audit JSON data copied.', 'success');
    });
  }

  // ==========================================
  // 8. AUTOMATED VIDEO INGESTION CONTROLLER
  // ==========================================
  const formVideoUpload = document.getElementById('form-video-upload');
  const uploadDropzone = document.getElementById('upload-dropzone');
  const inputVideoFile = document.getElementById('input-video-file');
  const inputVideoPath = document.getElementById('input-video-path');
  const selectedFileName = document.getElementById('selected-file-name');
  const inputSamplingRate = document.getElementById('input-sampling-rate');
  const labelSamplingVal = document.getElementById('label-sampling-val');
  const jobsListContainer = document.getElementById('jobs-list-container');
  const btnRefreshJobs = document.getElementById('btn-refresh-jobs');

  if (inputSamplingRate && labelSamplingVal) {
    inputSamplingRate.addEventListener('input', (e) => {
      const val = e.target.value;
      labelSamplingVal.textContent = `${val}x (Process 1 in ${val} frames)`;
    });
  }

  if (uploadDropzone && inputVideoFile) {
    uploadDropzone.addEventListener('click', () => inputVideoFile.click());
    inputVideoFile.addEventListener('change', () => {
      if (inputVideoFile.files.length > 0) {
        selectedFileName.textContent = `Selected: ${inputVideoFile.files[0].name} (${(inputVideoFile.files[0].size / (1024*1024)).toFixed(1)}MB)`;
      }
    });

    uploadDropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      uploadDropzone.classList.add('dragover');
    });
    uploadDropzone.addEventListener('dragleave', () => uploadDropzone.classList.remove('dragover'));
    uploadDropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      uploadDropzone.classList.remove('dragover');
      if (e.dataTransfer.files.length > 0) {
        inputVideoFile.files = e.dataTransfer.files;
        selectedFileName.textContent = `Selected: ${inputVideoFile.files[0].name} (${(inputVideoFile.files[0].size / (1024*1024)).toFixed(1)}MB)`;
      }
    });
  }

  if (formVideoUpload) {
    formVideoUpload.addEventListener('submit', async (e) => {
      e.preventDefault();
      const formData = new FormData();
      if (inputVideoFile && inputVideoFile.files.length > 0) {
        formData.append('file', inputVideoFile.files[0]);
      } else if (inputVideoPath && inputVideoPath.value.trim()) {
        formData.append('video_path', inputVideoPath.value.trim());
      } else {
        showToast('Input Required', 'Please select a video file or enter a local video file path.', 'warning');
        return;
      }

      formData.append('camera_id', document.getElementById('ingest-camera-id').value);
      formData.append('zone_id', document.getElementById('ingest-zone-id').value);
      formData.append('sampling_rate', inputSamplingRate ? inputSamplingRate.value : 2);

      try {
        showToast('Dispatching Pipeline', 'Uploading video and initializing intelligence job...', 'info');
        const resp = await fetch('/api/v1/upload', { method: 'POST', body: formData });
        const res = await resp.json();
        if (resp.ok) {
          showToast('Job Dispatched', `Job ID: ${res.job_id} is running in background.`, 'success');
          loadJobsList();
        } else {
          showToast('Ingestion Error', res.detail || 'Could not start ingestion job', 'error');
        }
      } catch (err) {
        showToast('Network Error', err.message, 'error');
      }
    });
  }

  async function loadJobsList() {
    if (!jobsListContainer) return;
    try {
      const resp = await fetch('/api/v1/jobs');
      const data = await resp.json();
      if (!data.jobs || data.jobs.length === 0) {
        jobsListContainer.innerHTML = `
          <p style="color:var(--text-muted); font-size:0.8rem; text-align:center; padding:30px;">
            No background jobs dispatched yet. Upload a video feed or launch the Bengaluru Mall scenario.
          </p>`;
        return;
      }

      const stagesList = ["UPLOADED", "VALIDATING", "PROCESSING", "TRACKING", "ANALYSING", "PREDICTING", "GENERATING REPORT", "COMPLETED"];

      jobsListContainer.innerHTML = data.jobs.map(j => {
        const curStage = j.current_stage || j.status;
        const curIdx = stagesList.indexOf(curStage);
        const isFailed = j.status === 'FAILED';
        const isCancelled = j.status === 'CANCELLED';

        const stagePills = stagesList.map((s, idx) => {
          let cls = 'stage-pill';
          if (isFailed && s === curStage) cls += ' failed';
          else if (s === curStage) cls += ' active';
          else if (curIdx >= idx) cls += ' completed';
          return `<span class="${cls}">${s}</span>`;
        }).join('');

        return `
          <div class="job-card">
            <div class="job-card-header">
              <span class="job-id">${j.job_id}</span>
              <div>
                <span class="badge ${j.status === 'COMPLETED' ? 'badge-success' : (j.status === 'FAILED' ? 'badge-danger' : 'badge-primary')}">${j.status}</span>
                <span style="font-family:var(--font-mono); font-size:0.75rem; color:var(--text-muted); margin-left:8px;">${j.progress}%</span>
              </div>
            </div>
            <div style="font-size:0.75rem; color:var(--text-secondary); margin-bottom:6px;">
              <strong>${j.camera_id}</strong> (${j.zone_id}) • File: <code>${j.filename}</code> • Sampling: ${j.sampling_rate || 2}x
            </div>
            <div class="progress-track" style="height:6px; margin-bottom:8px;">
              <div class="progress-fill ${j.status === 'FAILED' ? 'fill-danger' : 'fill-cyan'}" style="width: ${j.progress}%;"></div>
            </div>
            <div class="stage-stepper">${stagePills}</div>
            ${j.error_message ? `<div style="color:var(--rose-accent); font-size:0.72rem; margin-top:4px;">⚠ ${j.error_message}</div>` : ''}
            <div style="display:flex; justify-content:flex-end; gap:6px; margin-top:8px;">
              ${j.status !== 'COMPLETED' && j.status !== 'FAILED' && j.status !== 'CANCELLED' ? `
                <button class="btn btn-xs btn-outline btn-cancel-job" data-id="${j.job_id}">Cancel</button>
              ` : ''}
              ${j.status === 'FAILED' || j.status === 'CANCELLED' ? `
                <button class="btn btn-xs btn-cyan btn-retry-job" data-id="${j.job_id}">Retry</button>
              ` : ''}
            </div>
          </div>
        `;
      }).join('');

      // Wire cancel & retry
      document.querySelectorAll('.btn-cancel-job').forEach(b => {
        b.addEventListener('click', async (e) => {
          const jid = e.target.dataset.id;
          await fetch(`/api/v1/jobs/${jid}/cancel`, { method: 'POST' });
          showToast('Job Cancelled', `Job ${jid} cancelled.`, 'info');
          loadJobsList();
        });
      });
      document.querySelectorAll('.btn-retry-job').forEach(b => {
        b.addEventListener('click', async (e) => {
          const jid = e.target.dataset.id;
          await fetch(`/api/v1/jobs/${jid}/retry`, { method: 'POST' });
          showToast('Job Retried', `Retrying job ${jid}...`, 'info');
          loadJobsList();
        });
      });

    } catch (err) {
      console.log('Error loading jobs:', err);
    }
  }

  if (btnRefreshJobs) btnRefreshJobs.addEventListener('click', loadJobsList);

  // ==========================================
  // 9. BENGALURU MALL THEFT DEMONSTRATION
  // ==========================================
  const demoButtons = [
    document.getElementById('btn-run-theft-demo'),
    document.getElementById('btn-ingest-run-demo'),
    document.getElementById('btn-demo-launcher-box')
  ].filter(Boolean);

  const banner = document.getElementById('high-priority-banner');
  const btnBannerClose = document.getElementById('btn-banner-close');
  const btnBannerViewEvidence = document.getElementById('btn-banner-view-evidence');
  const btnBannerOpenCam = document.getElementById('btn-banner-open-cam');
  const btnBannerAcknowledge = document.getElementById('btn-banner-acknowledge');
  const btnBannerReview = document.getElementById('btn-banner-review');

  demoButtons.forEach(btn => {
    btn.addEventListener('click', async () => {
      showToast('Launching Mall Scenario', 'Running synchronized 5-camera incident demonstration...', 'info');
      try {
        const resp = await fetch('/api/v1/scenarios/mall-theft/run', { method: 'POST' });
        const res = await resp.json();
        if (resp.ok) {
          playAcousticAlarm(1.5, 960);
          showToast('Incident Flagged!', `Suspected theft event identified: ${res.incident_id}`, 'error');
          
          // Show Prominent Banner
          if (banner) {
            banner.style.display = 'block';
            document.getElementById('banner-incident-id').textContent = res.incident_id;
            document.getElementById('banner-camera-id').textContent = `${formatCameraId(res.primary_camera)} (Central Concourse)`;
          }

          // Switch matrix cameras dropdown
          if (camDropdown) {
            camDropdown.value = resolveMatrixCameraId(res.primary_camera || 'cam_office');
          }
        }
      } catch (err) {
        showToast('Demo Error', err.message, 'error');
      }
    });
  });

  if (btnBannerClose && banner) btnBannerClose.addEventListener('click', () => banner.style.display = 'none');

  if (btnBannerViewEvidence) {
    btnBannerViewEvidence.addEventListener('click', () => {
      switchInterface('view-evidence');
      loadEvidenceDossier('P17_SUSPECT');
      if (banner) banner.style.display = 'none';
    });
  }

  if (btnBannerOpenCam) {
    btnBannerOpenCam.addEventListener('click', () => {
      switchInterface('view-cameras');
      focusSingleCamera('cam_office');
      if (banner) banner.style.display = 'none';
    });
  }

  if (btnBannerAcknowledge) {
    btnBannerAcknowledge.addEventListener('click', async () => {
      try {
        await fetch('/api/v1/alerts/ALT-SX-0042/acknowledge', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ operator: 'Operator_Central' })
        });
        showToast('Alert Acknowledged', 'Incident SX-0042 acknowledged by security operator.', 'success');
        if (banner) banner.style.display = 'none';
      } catch (e) {
        if (banner) banner.style.display = 'none';
      }
    });
  }

  // ==========================================
  // 10. HUMAN-VERIFIED INCIDENT RESOLUTION MODAL
  // ==========================================
  const modalResolution = document.getElementById('modal-resolution-backdrop');
  const btnResClose = document.getElementById('modal-res-close-btn');
  const btnCancelResolution = document.getElementById('btn-cancel-resolution');
  const btnSaveResolution = document.getElementById('btn-save-resolution');
  const btnDossierReview = document.getElementById('btn-dossier-review-incident');

  function openResolutionModal(incId = 'SX-0042') {
    if (!modalResolution) return;
    document.getElementById('res-incident-id').value = incId;
    modalResolution.style.display = 'flex';
  }

  if (btnBannerReview) btnBannerReview.addEventListener('click', () => openResolutionModal('SX-0042'));
  if (btnDossierReview) btnDossierReview.addEventListener('click', () => {
    const activeIncId = document.getElementById('dossier-incident-id')?.textContent || 'SX-0042';
    openResolutionModal(activeIncId);
  });

  if (btnResClose && modalResolution) btnResClose.addEventListener('click', () => modalResolution.style.display = 'none');
  if (btnCancelResolution && modalResolution) btnCancelResolution.addEventListener('click', () => modalResolution.style.display = 'none');

  if (btnSaveResolution && modalResolution) {
    btnSaveResolution.addEventListener('click', async () => {
      const incId = document.getElementById('res-incident-id').value;
      const operator = document.getElementById('res-operator-name').value;
      const status = document.getElementById('res-status-select').value;
      const action = document.getElementById('res-action-taken').value;
      const notes = document.getElementById('res-notes').value;

      try {
        const resp = await fetch(`/api/v1/incidents/${incId}/status`, {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            status: status,
            operator: operator,
            action_taken: action,
            operator_notes: notes
          })
        });
        const res = await resp.json();
        if (resp.ok) {
          modalResolution.style.display = 'none';
          showToast('Decision Recorded', `Incident ${incId} updated to status: ${status}`, 'success');
          const activePid = document.getElementById('dossier-person-id')?.textContent || 'P17_SUSPECT';
          loadEvidenceDossier(activePid, incId);
        } else {
          showToast('Resolution Error', res.detail || 'Could not update status', 'error');
        }
      } catch (err) {
        showToast('Network Error', err.message, 'error');
      }
    });
  }

  // ==========================================
  // 11. EVIDENCE FUSION DOSSIER CONTROLLER
  // ==========================================
  const targetSelect = document.getElementById('evidence-target-select');
  const evidenceFeed = document.getElementById('evidence-records-feed');
  const catButtons = document.querySelectorAll('.evidence-cat-btn');

  let currentEvidenceItems = [];
  let currentActiveCategory = 'ALL';

  if (targetSelect) {
    targetSelect.addEventListener('change', () => loadEvidenceDossier(targetSelect.value));
  }

  catButtons.forEach(btn => {
    btn.addEventListener('click', (e) => {
      catButtons.forEach(b => b.classList.remove('active'));
      e.target.classList.add('active');
      currentActiveCategory = e.target.dataset.cat;
      renderEvidenceItems();
    });
  });

  async function loadEvidenceDossier(personId = 'P17_SUSPECT', incidentId = null) {
    if (!evidenceFeed) return;
    let activeCard = null;
    try {
      if (targetSelect && Array.from(targetSelect.options).some(o => o.value === personId)) {
        targetSelect.value = personId;
      }
      const q = incidentId ? `incident_id=${encodeURIComponent(incidentId)}` : `person_id=${encodeURIComponent(personId)}`;
      const cardResp = await fetch(`/api/v1/evidence/card?${q}`);
      if (cardResp.ok) {
        const card = await cardResp.json();
        activeCard = card;
        
        // 1. INCIDENT ID
        const elIncId = document.getElementById('dossier-incident-id');
        if (elIncId) elIncId.textContent = card.incident_id || 'UNKNOWN';

        // 2. EVENT TYPE
        const elEvType = document.getElementById('dossier-event-type');
        if (elEvType) elEvType.textContent = card.event_type || 'OBSERVED_EVENT';

        // 3. SOURCE CAMERA
        const elSrcCam = document.getElementById('dossier-source-cam');
        if (elSrcCam) elSrcCam.textContent = formatCameraIdsInText(card.source_camera || 'Unknown');

        // 4. EVENT TIMESTAMP
        const elTs = document.getElementById('dossier-timestamp');
        if (elTs) elTs.textContent = card.event_timestamp || '--:--:--';

        // 5. CURRENT TRACK
        const elTrack = document.getElementById('dossier-track-id');
        if (elTrack) elTrack.textContent = card.current_track || 'Track ID: Unavailable';

        // 6. GLOBAL PERSON ID
        const elPid = document.getElementById('dossier-person-id');
        if (elPid) elPid.textContent = card.global_person_id || personId;

        // 7. CROSS-CAMERA HISTORY
        const elCrossCam = document.getElementById('dossier-cross-cam-history');
        if (elCrossCam) elCrossCam.textContent = formatCameraIdsInText(card.cross_camera_history || 'WITHIN_CAMERA_ONLY');

        // 8. SUPPORTING EVIDENCE
        const elSuppEv = document.getElementById('dossier-supporting-evidence');
        if (elSuppEv) elSuppEv.textContent = formatCameraIdsInText(card.supporting_evidence || 'SPATIAL_INTERACTION_HEURISTIC (UNVERIFIED)');

        // 9. CONTEXTUAL RISK
        const elRisk = document.getElementById('dossier-risk-score');
        if (elRisk) elRisk.textContent = `${card.contextual_risk}/100`;

        // 10. EVIDENCE CONFIDENCE
        const elEvConf = document.getElementById('dossier-ev-conf');
        if (elEvConf) elEvConf.textContent = `${Math.round((card.evidence_confidence || 0) * 100)}%`;

        // 11. PREDICTION PROBABILITY
        const elPredProb = document.getElementById('dossier-pred-prob');
        if (elPredProb) {
          elPredProb.textContent = typeof card.prediction_probability === 'number' ? `${card.prediction_probability}%` : card.prediction_probability;
        }

        // 12. PREDICTED NEXT ZONE
        const elPredZone = document.getElementById('dossier-pred-zone');
        if (elPredZone) elPredZone.textContent = formatCameraIdsInText(card.predicted_next_zone || 'PREDICTION UNAVAILABLE');

        // 13. ETA
        const elPredEta = document.getElementById('dossier-pred-eta');
        if (elPredEta) elPredEta.textContent = card.eta || 'ETA UNAVAILABLE';

        // 14. PREDICTION UNCERTAINTY
        const elPredUncert = document.getElementById('dossier-pred-uncertainty');
        if (elPredUncert) elPredUncert.textContent = card.prediction_uncertainty || 'N/A';

        // 15. XAI EXPLANATION (optional if removed from Evidence Fusion)
        const elXai = document.getElementById('dossier-xai-explanation');
        if (elXai) elXai.textContent = formatCameraIdsInText(card.xai_explanation || 'No rule triggers logged.');

        // 16. RECOMMENDED MONITORING ACTION
        const elAction = document.getElementById('dossier-rec-action');
        if (elAction) elAction.textContent = formatCameraIdsInText(card.recommended_monitoring_action || 'Review footage and verify.');

        // 17. HUMAN REVIEW STATUS
        const elRev = document.getElementById('dossier-review-status');
        if (elRev) elRev.textContent = card.human_review_status || 'NEW';

        // Risk badge
        const elBadge = document.getElementById('dossier-risk-badge');
        if (elBadge) {
          elBadge.className = card.contextual_risk >= 80 ? 'badge badge-danger' : card.contextual_risk >= 50 ? 'badge badge-warning' : 'badge badge-success';
          elBadge.textContent = card.contextual_risk >= 80 ? 'CRITICAL' : card.contextual_risk >= 50 ? 'ELEVATED' : 'NOMINAL';
        }

        // Simulation lineage notice
        const elSim = document.getElementById('dossier-sim-notice');
        if (elSim) {
          elSim.textContent = card.simulation_notice;
          elSim.style.color = card.is_simulation ? 'var(--amber-accent)' : 'var(--cyan-accent)';
        }
      }

      // Load categorized evidence items from /api/v1/persons/{personId}/evidence
      const evResp = await fetch(`/api/v1/persons/${encodeURIComponent(personId)}/evidence`);
      if (evResp.ok) {
        const evData = await evResp.json();
        const allItems = [];
        if (evData.categorized_evidence) {
          if (Array.isArray(evData.categorized_evidence)) {
            evData.categorized_evidence.forEach(item => allItems.push(item));
          } else {
            Object.keys(evData.categorized_evidence).forEach(cat => {
              const arr = evData.categorized_evidence[cat];
              if (Array.isArray(arr)) {
                arr.forEach(item => allItems.push(item));
              }
            });
          }
        }
        currentEvidenceItems = allItems;
        renderEvidenceItems();
      } else {
        currentEvidenceItems = [];
        renderEvidenceItems();
      }

      const effPid = activeCard?.global_person_id || personId;
      const effIncId = activeCard?.incident_id || incidentId;
      drawStationTopology(activeCard);
      loadPriorityCameraRecommendation(effPid, effIncId);
    } catch (e) {
      console.log('Error loading dossier:', e);
    }
  }

  // Wire Download Forensic Report button
  const btnDossierDownload = document.getElementById('btn-dossier-download-report');
  if (btnDossierDownload) {
    btnDossierDownload.addEventListener('click', () => {
      const incId = document.getElementById('dossier-incident-id')?.textContent || 'SX-0042';
      window.open(`/api/v1/incidents/${encodeURIComponent(incId)}/report?format=html`, '_blank');
    });
  }

  // Dynamic Camera Fetch & Configuration (Phase 9 & 16)
  async function fetchAndPopulateCameras() {
    try {
      const resp = await fetch('/api/v1/cameras');
      if (!resp.ok) return;
      const data = await resp.json();
      const cams = data.cameras || [];
      if (!cams.length) return;

      cams.forEach(c => {
        const resolvedCamNum = CAM_NUM_MAP[c.id] || (c.cam_num && !c.cam_num.includes('cam_') ? c.cam_num : CAM_NUM_MAP[c.id] || c.id);
        c.cam_num = resolvedCamNum;
        if (!camerasData[c.id]) {
          camerasData[c.id] = {
            id: c.id,
            cam_num: resolvedCamNum,
            name: `${resolvedCamNum} ${c.clean_name || c.name || ''}`.trim(),
            clean_name: c.clean_name || c.name || '',
            category: c.clean_name || c.location || 'Unknown',
            zone: c.zone || 'Unassigned',
            video: `/videos/${c.video || c.id + '.mp4'}`,
            threat_level: 'NORMAL',
            risk_score: 25.0,
            active_persons: 0,
            anomaly: 'Nominal Area Surveillance',
            reason: `Active surveillance feed in ${c.clean_name || c.name}.`,
            factors: { dwell: 10, prox: 10, heading: 5, vel: 5, hist: 0 },
            target: 'Nominal',
            hud: `${resolvedCamNum} ${c.clean_name || c.name || ''}`.trim()
          };
        } else {
          camerasData[c.id].cam_num = resolvedCamNum;
          if (c.clean_name) camerasData[c.id].clean_name = c.clean_name;
          camerasData[c.id].name = `${resolvedCamNum} ${c.clean_name || camerasData[c.id].clean_name || ''}`.trim();
          camerasData[c.id].category = c.clean_name || c.location || camerasData[c.id].category;
          camerasData[c.id].hud = `${resolvedCamNum} ${c.clean_name || camerasData[c.id].clean_name || ''}`.trim();
        }
      });

      const ddIds = ['camera-select-dropdown', 'xai-area-select', 'guard-area-select'];
      ddIds.forEach(id => {
        const dd = document.getElementById(id);
        if (!dd) return;
        const currentVal = dd.value;
        const hasAll = dd.querySelector('option[value="all"]');
        dd.innerHTML = '';
        if (hasAll) {
          const optAll = document.createElement('option');
          optAll.value = 'all';
          optAll.textContent = 'Matrix View (8 Cameras)';
          dd.appendChild(optAll);
        }
        cams.forEach(c => {
          const opt = document.createElement('option');
          opt.value = c.id;
          const resolvedNum = CAM_NUM_MAP[c.id] || c.cam_num;
          opt.textContent = `${resolvedNum ? resolvedNum + ' ' : ''}${c.clean_name || c.name || c.id}`.trim();
          dd.appendChild(opt);
        });
        if (currentVal && dd.querySelector(`option[value="${currentVal}"]`)) {
          dd.value = currentVal;
        }
      });

      cams.forEach((c, idx) => {
        const card = document.querySelector(`.cam-feed-card[data-cam="${c.id}"]`) ||
                     document.querySelectorAll('.cam-feed-card')[idx];
        if (card) {
          card.setAttribute('data-cam', c.id);
          card.id = `card-${c.id}`;
          const resolvedNum = CAM_NUM_MAP[c.id] || c.cam_num || `CAM-0${idx + 1}`;
          const numSpan = card.querySelector('.cam-number');
          if (numSpan) {
            numSpan.textContent = resolvedNum;
          }
          const title = card.querySelector('.cam-area-title');
          if (title) {
            title.textContent = c.clean_name || c.name || ('Camera ' + (idx + 1));
          }
          if (c.video) {
            const vid = card.querySelector('video.feed-video');
            if (vid && !vid.src.endsWith(c.video)) {
              vid.src = `/videos/${c.video}`;
            }
          }
        }
      });
    } catch (e) {
      console.warn('fetchAndPopulateCameras failed:', e);
    }
  }

  function renderEvidenceItems() {
    if (!evidenceFeed) return;
    const seen = new Set();
    const dedupedItems = [];
    for (const item of currentEvidenceItems) {
      const cat = item.category || item.evidence_type || 'OBSERVED';
      const cam = formatCameraId(item.camera_id || 'Network');
      const ts = item.timestamp || '';
      const summary = formatCameraIdsInText(item.summary || item.details?.summary || 'Observation logged');
      const key = item.event_id ? String(item.event_id) : `${cat}|${cam}|${ts}|${summary}`;
      if (!seen.has(key)) {
        seen.add(key);
        dedupedItems.push(item);
      }
    }

    const filtered = currentActiveCategory === 'ALL'
      ? dedupedItems
      : dedupedItems.filter(i => (i.category || i.evidence_type) === currentActiveCategory);

    if (filtered.length === 0) {
      evidenceFeed.innerHTML = `<p style="color:var(--text-muted); font-size:0.75rem; padding:20px; text-align:center;">No ${currentActiveCategory} evidence items recorded yet.</p>`;
      return;
    }

    evidenceFeed.innerHTML = filtered.map(item => `
      <div class="evidence-card ${item.category || 'OBSERVED'}">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <span style="font-family:var(--font-mono); font-size:0.68rem; font-weight:700; color:var(--cyan-accent);">${item.category || 'OBSERVED'} • ${formatCameraId(item.camera_id || 'Network')}</span>
          <span style="font-family:var(--font-mono); font-size:0.65rem; color:var(--text-muted);">${item.timestamp || ''}</span>
        </div>
        <p style="font-size:0.76rem; color:var(--text-primary); margin-bottom:4px;">${formatCameraIdsInText(item.summary || item.details?.summary || 'Observation logged')}</p>
        <div style="font-size:0.65rem; color:var(--emerald-accent); font-family:var(--font-mono);">
          Evidence Confidence: ${Math.round((item.confidence || 0.9) * 100)}%
        </div>
      </div>
    `).join('');
  }

  async function loadPriorityCameraRecommendation(personId = null, incidentId = null) {
    try {
      const params = new URLSearchParams();
      if (personId) params.set('person_id', personId);
      if (incidentId && incidentId !== 'NO-INCIDENT') params.set('incident_id', incidentId);
      const qs = params.toString() ? `?${params.toString()}` : '';
      const resp = await fetch(`/api/v1/cameras/priority${qs}`);
      if (resp.ok) {
        const data = await resp.json();
        const box = document.getElementById('priority-camera-box');
        if (box) {
          const etaBadge = document.getElementById('priority-eta-badge');
          const btnFocus = document.getElementById('btn-focus-priority-cam');
          if (!data.priority_camera_id) {
            document.getElementById('priority-cam-name').textContent = data.priority_zone || 'PREDICTION UNAVAILABLE';
            document.getElementById('priority-cam-reason').textContent = formatCameraIdsInText(data.reason || 'No forward trajectory prediction available.');
            if (etaBadge) etaBadge.textContent = 'Next-Zone ETA: UNAVAILABLE';
            if (btnFocus) {
              btnFocus.disabled = true;
              btnFocus.innerHTML = '&#128269; Prediction Unavailable';
            }
          } else {
            const displayCam = formatCameraId(data.priority_camera_id);
            document.getElementById('priority-cam-name').textContent = `${displayCam}: ${data.priority_zone}`;
            document.getElementById('priority-cam-reason').textContent = formatCameraIdsInText(data.reason);
            if (etaBadge) {
              etaBadge.textContent = data.eta_seconds ? `Next-Zone ETA: ${Math.round(data.eta_seconds)}s` : 'Next-Zone ETA: UNAVAILABLE';
            }
            if (btnFocus) {
              btnFocus.disabled = false;
              btnFocus.dataset.targetCam = resolveMatrixCameraId(data.priority_camera_id);
              const camNumSuffix = displayCam.replace('CAM-', '');
              btnFocus.innerHTML = `&#128269; Switch Matrix Focus to Camera ${camNumSuffix}`;
            }
          }
        }
      }
    } catch (e) {}
  }

  function drawStationTopology(card = null) {
    const canvas = document.getElementById('canvas-station-topology');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width, h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const nodes = [
      { id: 'CAM-01', x: 40, y: 160, label: 'Concourse' },
      { id: 'CAM-02', x: 95, y: 110, label: 'Passage' },
      { id: 'CAM-03', x: 155, y: 70, label: 'Escalator' },
      { id: 'CAM-04', x: 215, y: 110, label: 'Upper Gall.' },
      { id: 'CAM-05', x: 255, y: 160, label: 'Exit Portal' }
    ];

    const srcCam = card ? formatCameraId((card.source_camera || '').split(' ')[0]) : 'CAM-01';
    const predText = card ? formatCameraIdsInText(card.predicted_next_zone || '') : 'CAM-05';
    const predMatch = predText.match(/CAM-0[1-8]/);
    const destCam = predMatch ? predMatch[0] : 'CAM-05';

    // Draw Edges
    ctx.strokeStyle = 'rgba(2, 132, 199, 0.35)';
    ctx.lineWidth = 2;
    for (let i = 0; i < nodes.length - 1; i++) {
      ctx.beginPath();
      ctx.moveTo(nodes[i].x, nodes[i].y);
      ctx.lineTo(nodes[i+1].x, nodes[i+1].y);
      ctx.stroke();
    }

    // Draw Forecasted Path (Red dashed arrow to predicted destination)
    const srcIdx = Math.max(0, nodes.findIndex(n => n.id === srcCam));
    const destIdx = Math.max(srcIdx, nodes.findIndex(n => n.id === destCam));
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = '#dc2626';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(nodes[srcIdx].x, nodes[srcIdx].y);
    for (let i = srcIdx + 1; i <= destIdx; i++) {
      ctx.lineTo(nodes[i].x, nodes[i].y);
    }
    ctx.stroke();
    ctx.setLineDash([]);

    // Draw Nodes
    nodes.forEach((n) => {
      ctx.fillStyle = n.id === destCam ? '#d97706' : (n.id === srcCam ? '#dc2626' : '#0284c7');
      ctx.beginPath();
      ctx.arc(n.x, n.y, 9, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#0f172a';
      ctx.font = 'bold 9px JetBrains Mono';
      ctx.textAlign = 'center';
      ctx.fillText(n.id, n.x, n.y - 12);
    });
  }

  // ==========================================
  // 12. REAL-TIME POLLING & LIVELINESS
  // ==========================================
  async function pollLiveTelemetry() {
    try {
      const resp = await fetch('/api/v1/live/updates');
      if (resp.ok) {
        const data = await resp.json();
        const ov = data.overview || {};
        const badgeAlerts = document.getElementById('badge-alert-count');
        if (badgeAlerts && ov.active_alerts_count !== undefined) {
          badgeAlerts.textContent = ov.active_alerts_count;
        }

        const badgeJobs = document.getElementById('badge-jobs-count');
        if (badgeJobs) {
          if (ov.processing_jobs_count > 0) {
            badgeJobs.style.display = 'inline-block';
            badgeJobs.textContent = ov.processing_jobs_count;
          } else {
            badgeJobs.style.display = 'none';
          }
        }
      }
    } catch (e) {}
  }
  setInterval(pollLiveTelemetry, 4000);

  // Quick Ingest Button
  const btnQuickUpload = document.getElementById('btn-quick-upload');
  if (btnQuickUpload) {
    btnQuickUpload.addEventListener('click', () => switchInterface('view-ingest'));
  }

  // Download PDF Report Button
  const modalDownloadReportBtn = document.getElementById('modal-download-report-btn');
  if (modalDownloadReportBtn) {
    modalDownloadReportBtn.addEventListener('click', () => {
      window.open('/api/v1/incidents/SX-0042/report?format=html', '_blank');
    });
  }

  // Focus Priority Camera Button
  const btnFocusPriorityCam = document.getElementById('btn-focus-priority-cam');
  if (btnFocusPriorityCam) {
    btnFocusPriorityCam.addEventListener('click', () => {
      const targetCam = btnFocusPriorityCam.dataset.targetCam || 'cam_restaurant';
      switchInterface('view-cameras');
      focusSingleCamera(targetCam);
      showToast('Camera Focused', `Switched focus to priority monitoring feed (${formatCameraId(targetCam)}).`, 'info');
    });
  }

  // Initialize
  if (typeof io !== 'undefined' && !window.__sentinelSocket) {
    const socket = io({ reconnection: true, reconnectionAttempts: 10, reconnectionDelay: 1500 });
    window.__sentinelSocket = socket;
    const seenAckIds = new Set();

    socket.on('connect', () => {
      console.log('[Socket.IO] Main Command Center connected:', socket.id);
    });

    socket.on('disconnect', (reason) => {
      console.warn('[Socket.IO] Main Command Center disconnected:', reason);
    });

    socket.on('connect_error', (err) => {
      console.warn('[Socket.IO] Connection error:', err.message);
    });

    socket.on('dispatch_acknowledged', (data) => {
      if (!data) return;
      const ackId = data.action_id || `${data.timestamp || ''}`;
      if (ackId && seenAckIds.has(ackId)) return;
      if (ackId) seenAckIds.add(ackId);

      showToast(
        'Guard Acknowledged',
        `Directive ${data.action_id || 'N/A'} acknowledged by guard unit.`,
        'success'
      );

      const logFeed = document.getElementById('dispatch-log-feed');
      if (logFeed) {
        const entry = document.createElement('div');
        entry.style.cssText = 'padding:6px 8px; margin-bottom:6px; border-left:3px solid var(--emerald-accent); background:var(--bg-tertiary); font-size:0.75rem;';
        entry.textContent = `[ACK] Directive ${data.action_id || 'N/A'} acknowledged at ${data.timestamp || new Date().toISOString()}`;
        logFeed.prepend(entry);
      }
    });
  }

  fetchAndPopulateCameras();
  loadEvidenceDossier('P17_SUSPECT', 'SX-0042');
  renderXAI('cam_office');
  renderGuardsList();
  renderAlertsList('ALL');
  loadJobsList();
});

