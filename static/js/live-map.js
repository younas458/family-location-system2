// Powers templates/location/map.html
//
// Responsibilities:
//  1. Render a Leaflet/OpenStreetMap map with one marker per family member.
//  2. If the CURRENT user has location_consent enabled, watch their
//     browser GPS position (navigator.geolocation.watchPosition) and
//     push updates over the /ws/location/<family_id>/ WebSocket.
//  3. Listen for other members' updates over the same socket and move
//     their markers live.
//  4. Wire up the SOS button.
//
// NOTE: this file expects a few global config values to be injected by
// the template via a small inline <script> block: FAMILY_ID, HAS_CONSENT,
// CURRENT_USER_ID.

(function () {
  if (typeof FAMILY_ID === 'undefined') return;

  const map = L.map('liveMap').setView([24.7136, 46.6753], 12); // default Riyadh; auto-fits once markers arrive
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19,
  }).addTo(map);

  const markers = {};      // user_id -> L.marker
  const sosMarkers = {};   // alert_id -> L.marker
  let hasFitBounds = false;

  function initials(name) {
    return (name || '?').split(' ').map(p => p[0]).slice(0, 2).join('').toUpperCase();
  }

  function upsertMarker(m) {
    const latlng = [m.latitude, m.longitude];
    const label = m.full_name || m.username;
    const popupHtml = `
      <div class="fw-bold">${label}</div>
      <div class="small text-muted">${m.address || 'Address unavailable'}</div>
      <div class="small">Lat: ${Number(m.latitude).toFixed(5)}, Lng: ${Number(m.longitude).toFixed(5)}</div>
      <div class="small">Updated: ${new Date(m.updated_at).toLocaleTimeString()}</div>
      ${m.battery != null ? `<div class="small"><i class="bi bi-battery-half"></i> ${m.battery}%</div>` : ''}
      <div class="small ${m.is_online ? 'text-success' : 'text-secondary'}">
        ${m.is_online ? '● Online' : '○ Offline'}
      </div>`;

    if (markers[m.user_id]) {
      markers[m.user_id].setLatLng(latlng).setPopupContent(popupHtml);
    } else {
      const icon = L.divIcon({
        className: 'family-marker',
        html: `<div class="avatar-circle" style="width:38px;height:38px;font-size:.85rem;">${initials(label)}</div>`,
        iconSize: [38, 38],
      });
      markers[m.user_id] = L.marker(latlng, { icon }).addTo(map).bindPopup(popupHtml);
    }

    updateMemberListRow(m);

    if (!hasFitBounds) fitAllMarkers();
  }

  function fitAllMarkers() {
    const all = Object.values(markers);
    if (all.length === 0) return;
    const group = L.featureGroup(all);
    map.fitBounds(group.getBounds().pad(0.3));
    hasFitBounds = true;
  }

  function updateMemberListRow(m) {
    const row = document.querySelector(`[data-member-row="${m.user_id}"]`);
    if (!row) return;
    const dot = row.querySelector('.status-dot');
    if (dot) {
      dot.classList.toggle('online', m.is_online);
      dot.classList.toggle('offline', !m.is_online);
    }
    const addr = row.querySelector('.member-address');
    if (addr) addr.textContent = m.address || 'Address unavailable';
    const time = row.querySelector('.member-updated');
    if (time) time.textContent = new Date(m.updated_at).toLocaleTimeString();
    const batt = row.querySelector('.member-battery');
    if (batt && m.battery != null) batt.textContent = `${m.battery}%`;
  }

  function addSosMarker(payload) {
    const latlng = [payload.latitude, payload.longitude];
    const icon = L.divIcon({
      className: 'sos-marker',
      html: '<div style="background:#d61f1f;color:#fff;border-radius:50%;width:34px;height:34px;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 4px rgba(214,31,31,.35);"><i class="bi bi-exclamation-triangle-fill"></i></div>',
      iconSize: [34, 34],
    });
    const marker = L.marker(latlng, { icon }).addTo(map)
      .bindPopup(`<b class="text-danger">SOS ALERT</b><br>${payload.triggered_by_name || 'A family member'}<br>${payload.message || ''}`)
      .openPopup();
    sosMarkers[payload.id] = marker;
  }

  const socket = connectResilientSocket(`/ws/location/${FAMILY_ID}/`, {
    onMessage: function (data) {
      if (data.type === 'location.snapshot') {
        data.members.forEach(upsertMarker);
      } else if (data.type === 'location.update') {
        upsertMarker(data);
      } else if (data.type === 'sos.alert') {
        addSosMarker(data);
      } else if (data.type === 'error') {
        console.warn('Location WS error:', data.detail);
      }
    },
  });

  // --- GPS sharing (only if this user has consented) ----------------------
  if (typeof HAS_CONSENT !== 'undefined' && HAS_CONSENT && navigator.geolocation) {
    navigator.geolocation.watchPosition(
      (position) => {
        socket.send({
          type: 'location.update',
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy,
          battery: window.__lastBatteryLevel || null,
        });
      },
      (err) => console.warn('Geolocation error:', err.message),
      { enableHighAccuracy: true, maximumAge: 5000, timeout: 15000 }
    );

    if (navigator.getBattery) {
      navigator.getBattery().then((battery) => {
        window.__lastBatteryLevel = Math.round(battery.level * 100);
        battery.addEventListener('levelchange', () => {
          window.__lastBatteryLevel = Math.round(battery.level * 100);
        });
      });
    }
  }

  // --- SOS button -----------------------------------------------------------
  const sosBtn = document.getElementById('sosButton');
  if (sosBtn) {
    sosBtn.addEventListener('click', function () {
      if (!confirm('Send an emergency SOS alert to your whole family right now?')) return;
      const send = (lat, lng) => {
        apiFetch('/api/v1/alerts/sos/trigger/', {
          method: 'POST',
          body: JSON.stringify({ family: FAMILY_ID, latitude: lat, longitude: lng }),
        }).then(() => {
          showToast('SOS alert sent to your family.', 'danger');
        }).catch((e) => showToast('Failed to send SOS: ' + e.message, 'danger'));
      };
      if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
          (pos) => send(pos.coords.latitude, pos.coords.longitude),
          () => send(24.7136, 46.6753) // fallback if GPS denied at the exact moment
        );
      }
    });
  }
})();
