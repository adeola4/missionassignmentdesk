'use client';
import { useState, useEffect } from 'react';

const SHEET_CSV = 'https://docs.google.com/spreadsheets/d/1_EOInYcdb4KiuoYseWpmeqd5k555eExxmmLZNWIjveE/gviz/tq?tqx=out:csv&sheet=Daily%20Tracker';

function parseCSV(text) {
  const rows = [];
  let current = [];
  let inQuotes = false;
  let field = '';
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (char === '"') {
      if (inQuotes && text[i + 1] === '"') {
        field += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (char === ',' && !inQuotes) {
      current.push(field.trim());
      field = '';
    } else if ((char === '\n' || char === '\r') && !inQuotes) {
      if (field || current.length > 0) {
        current.push(field.trim());
        if (current.length > 1 || current[0] !== '') rows.push(current);
        current = [];
        field = '';
      }
    } else {
      field += char;
    }
  }
  if (field || current.length > 0) {
    current.push(field.trim());
    if (current.length > 1 || current[0] !== '') rows.push(current);
  }
  return rows;
}

const COLUMNS = ['Timestamp', 'Staff ID', 'Staff Name', 'Date', 'Check-in Count', 'Current Task', 'Mission ID', 'Mission Title', 'Mission Status', 'Pct Complete', 'Blockers', 'Hours Office', 'Hours Value', 'Notes', 'Edit Type'];

export default function TrackerHQ() {
  const [rows, setRows] = useState([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(SHEET_CSV)
      .then(r => r.text())
      .then(text => {
        const parsed = parseCSV(text);
        const data = parsed.slice(1).map(row => {
          const obj = {};
          COLUMNS.forEach((col, i) => obj[col] = row[i] || '');
          return obj;
        }).filter(r => r['Staff ID'] && r['Date']);
        setRows(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const filtered = filter === 'all' ? rows : rows.filter(r => r['Staff ID'] === filter);
  const staff = [...new Set(rows.map(r => r['Staff ID']))];

  const stats = {
    totalCheckins: rows.length,
    activeStaff: staff.length,
    blocked: rows.filter(r => r['Blockers']).length,
    completed: rows.filter(r => r['Mission Status'] === 'completed').length,
    totalOfficeHours: rows.reduce((sum, r) => sum + parseFloat(r['Hours Office'] || 0), 0),
  };

  if (loading) return (
    <div style={{ minHeight: '100vh', background: '#0a0a0a', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: '48px', marginBottom: '20px' }}>◕‿◕)</div>
        <div style={{ color: '#888' }}>Loading mission data...</div>
      </div>
    </div>
  );

  return (
    <div style={{ minHeight: '100vh', background: '#0a0a0a', color: '#e0e0e0', fontFamily: 'system-ui, sans-serif' }}>
      <div style={{ maxWidth: '1400px', margin: '0 auto', padding: '40px 20px' }}>
        <div style={{ marginBottom: '40px', borderBottom: '1px solid #222', paddingBottom: '20px' }}>
          <h1 style={{ fontSize: '32px', fontWeight: '700', margin: '0 0 8px 0', color: '#fff' }}>Mission HQ</h1>
          <p style={{ color: '#888', margin: 0 }}>TAN Daily Status Tracker — Real-time operational view</p>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '40px' }}>
          {[
            { label: 'Total Check-ins', value: stats.totalCheckins, color: '#3b82f6' },
            { label: 'Active Staff', value: stats.activeStaff, color: '#10b981' },
            { label: 'Blocked', value: stats.blocked, color: '#ef4444' },
            { label: 'Completed', value: stats.completed, color: '#22c55e' },
            { label: 'Office Hours', value: `${stats.totalOfficeHours.toFixed(1)}h`, color: '#f59e0b' },
          ].map(stat => (
            <div key={stat.label} style={{ background: '#111', border: '1px solid #222', borderRadius: '8px', padding: '20px' }}>
              <div style={{ color: '#888', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '8px' }}>{stat.label}</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: stat.color }}>{stat.value}</div>
            </div>
          ))}
        </div>

        <div style={{ display: 'flex', gap: '12px', marginBottom: '24px', flexWrap: 'wrap' }}>
          <select value={filter} onChange={e => setFilter(e.target.value)} style={{ background: '#111', color: '#fff', border: '1px solid #222', borderRadius: '6px', padding: '8px 12px', fontSize: '14px' }}>
            <option value="all">All Staff</option>
            {staff.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
          <div style={{ color: '#666', fontSize: '13px', display: 'flex', alignItems: 'center' }}>
            {filtered.length} entries
          </div>
        </div>

        <div style={{ background: '#111', border: '1px solid #222', borderRadius: '8px', overflow: 'hidden' }}>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#0a0a0a', borderBottom: '1px solid #222' }}>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#888', fontWeight: '600', fontSize: '11px', textTransform: 'uppercase' }}>Time</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#888', fontWeight: '600', fontSize: '11px', textTransform: 'uppercase' }}>Staff</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#888', fontWeight: '600', fontSize: '11px', textTransform: 'uppercase' }}>Current Task</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#888', fontWeight: '600', fontSize: '11px', textTransform: 'uppercase' }}>Mission</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#888', fontWeight: '600', fontSize: '11px', textTransform: 'uppercase' }}>Status</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#888', fontWeight: '600', fontSize: '11px', textTransform: 'uppercase' }}>Progress</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#888', fontWeight: '600', fontSize: '11px', textTransform: 'uppercase' }}>Blockers</th>
                  <th style={{ padding: '12px', textAlign: 'right', color: '#888', fontWeight: '600', fontSize: '11px', textTransform: 'uppercase' }}>Hours</th>
                </tr>
              </thead>
              <tbody>
                {filtered.slice().reverse().map((row, i) => {
                  const statusColors = {
                    'in_progress': '#3b82f6',
                    'completed': '#22c55e',
                    'blocked': '#ef4444',
                    'not_started': '#6b7280',
                  };
                  const statusColor = statusColors[row['Mission Status']] || '#6b7280';
                  return (
                    <tr key={i} style={{ borderBottom: '1px solid #1a1a1a' }}>
                      <td style={{ padding: '12px', color: '#888', whiteSpace: 'nowrap' }}>{row['Timestamp']}</td>
                      <td style={{ padding: '12px' }}>
                        <div style={{ fontWeight: '600', color: '#fff' }}>{row['Staff Name'] || row['Staff ID']}</div>
                        <div style={{ fontSize: '11px', color: '#666' }}>{row['Staff ID']}</div>
                      </td>
                      <td style={{ padding: '12px', maxWidth: '300px' }}>{row['Current Task']}</td>
                      <td style={{ padding: '12px' }}>
                        <div style={{ fontSize: '12px' }}>{row['Mission Title'] || row['Mission ID']}</div>
                        {row['Mission ID'] && <div style={{ fontSize: '10px', color: '#666', fontFamily: 'monospace' }}>{row['Mission ID']}</div>}
                      </td>
                      <td style={{ padding: '12px' }}>
                        {row['Mission Status'] && (
                          <span style={{ background: `${statusColor}22`, color: statusColor, padding: '4px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: '600', textTransform: 'uppercase' }}>
                            {row['Mission Status']}
                          </span>
                        )}
                      </td>
                      <td style={{ padding: '12px' }}>
                        {row['Pct Complete'] && (
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <div style={{ flex: 1, height: '4px', background: '#222', borderRadius: '2px', overflow: 'hidden' }}>
                              <div style={{ width: `${row['Pct Complete']}%`, height: '100%', background: '#3b82f6' }} />
                            </div>
                            <span style={{ fontSize: '11px', color: '#888', minWidth: '32px' }}>{row['Pct Complete']}%</span>
                          </div>
                        )}
                      </td>
                      <td style={{ padding: '12px', color: row['Blockers'] ? '#ef4444' : '#666', fontSize: '12px', maxWidth: '200px' }}>
                        {row['Blockers'] || '—'}
                      </td>
                      <td style={{ padding: '12px', textAlign: 'right', color: '#888', fontSize: '12px' }}>
                        {parseFloat(row['Hours Office'] || 0).toFixed(1)}h
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div style={{ marginTop: '40px', paddingTop: '20px', borderTop: '1px solid #222', textAlign: 'center', color: '#666', fontSize: '12px' }}>
          TAN Mission HQ — Live data from Google Sheets — Last updated: {new Date().toLocaleString()}
        </div>
      </div>
    </div>
  );
}
