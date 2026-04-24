import React, { useState } from 'react';
import { Search, MapPin, GraduationCap, ArrowRight, Info, ExternalLink, Calendar } from 'lucide-react';
import data from './assets/data.json';

function App() {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedDegree, setSelectedDegree] = useState('Todos');
  const [selectedDestination, setSelectedDestination] = useState('Todos');

  const allPossibleDegrees = [
    'Ingeniería Informática', 
    'Ingeniería del Software', 
    'Ingeniería de la Salud', 
    'Ciberseguridad e Inteligencia Artificial',
    'Doble Grado Matemáticas e Informática'
  ];

  const degrees = ['Todos', ...allPossibleDegrees];
  const destinations = ['Todos', ...new Set(data.map(item => item.destination))].filter(d => d !== 'Varios');

  const filteredData = data.filter(item => {
    const matchesDegree = selectedDegree === 'Todos' || item.degree === selectedDegree;
    const matchesDestination = selectedDestination === 'Todos' || item.destination === selectedDestination;
    const matchesSearch = 
      item.uma.some(u => u.name.toLowerCase().includes(searchTerm.toLowerCase())) ||
      item.destination.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.destination_subjects.some(s => s.name.toLowerCase().includes(searchTerm.toLowerCase()));
    return matchesDegree && matchesDestination && matchesSearch;
  });

  return (
    <div className="app-container">
      <header>
        <h1>ERASMUS+</h1>
        <p className="subtitle">Histórico de Reconocimientos — Destinos del tutor Domingo López</p>
      </header>

      <section className="search-section">
        <div className="search-container">
          <Search size={22} color="#64748b" style={{ marginLeft: '1rem' }} />
          <input 
            type="text" 
            className="search-input" 
            placeholder="Busca destino o asignatura..." 
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <div className="filters-container">
          <div className="search-container filter-box">
            <GraduationCap size={20} color="#64748b" style={{ marginLeft: '1rem' }} />
            <select 
              value={selectedDegree} 
              onChange={(e) => setSelectedDegree(e.target.value)}
              className="search-input filter-select"
            >
              {degrees.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>

          <div className="search-container filter-box">
            <MapPin size={20} color="#64748b" style={{ marginLeft: '1rem' }} />
            <select 
              value={selectedDestination} 
              onChange={(e) => setSelectedDestination(e.target.value)}
              className="search-input filter-select"
            >
              {destinations.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
        </div>
      </section>

      <main className="results-grid">
        {filteredData.map((item, index) => (
          <div className={`card horizontal-card ${item.is_bolsa ? 'bolsa-card' : ''}`} key={item.id} style={{ animationDelay: `${index * 0.05}s` }}>
            <div className="card-content">
              <div className="card-header-horizontal">
                <div className="dest-info">
                  <MapPin size={16} className="pin-icon" />
                  <span className="destination-name">{item.destination}</span>
                </div>
                <div className="degree-info">{item.degree}</div>
              </div>

              <div className="recognition-horizontal">
                <div className="side-panel uma-panel">
                  <div className="panel-label">ORIGEN (UMA)</div>
                  {item.uma.map((u, i) => (
                    <div key={i} className="subject-row">
                      <div className="subject-name-small">{u.name}</div>
                      <div className="subject-meta-row">
                        <span className="subject-credits-mini">{u.credits} ECTS</span>
                        {u.url && (
                          <a href={u.url} target="_blank" rel="noreferrer" className="guia-mini-link">
                            Guía Docente <ExternalLink size={10} />
                          </a>
                        )}
                      </div>
                    </div>
                  ))}
                </div>

                <div className="flow-arrow">
                  <ArrowRight size={24} />
                </div>

                <div className="side-panel dest-panel">
                  <div className="panel-label">DESTINO</div>
                  {item.destination_subjects.map((d, i) => (
                    <div key={i} className="subject-row">
                      <div className="subject-name-small">{d.name}</div>
                      <div className="subject-meta-row">
                        <span className="subject-credits-mini">{d.credits > 0 ? `${d.credits} ECTS` : ''}</span>
                        {d.url && (
                          <a href={d.url} target="_blank" rel="noreferrer" className="guia-mini-link">
                            {d.url.includes('/course/') ? 'Guía Docente' : 'Ver programa'} <ExternalLink size={10} />
                          </a>
                        )}
                        {d.role && <span className={`role-pill ${d.role.toLowerCase()}`}>{d.role}</span>}
                        {d.role === 'Complementaria' && <span className="complementaria-label">Para completar 6 ECTS</span>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {(item.count > 1 || item.year) && (
                <div className="card-footer-horizontal">
                  <div className="frequency-tag">
                    <Calendar size={12} />
                    <span>
                      {item.count > 1 ? `${item.count} veces` : 'Acuerdo'} 
                      {item.year_summary ? ` (${item.year_summary})` : (item.year ? ` (${item.year})` : '')}
                    </span>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
      </main>

      {filteredData.length === 0 && (
        <div className="empty-state">
          <Info size={48} className="empty-icon" />
          {selectedDegree === 'Ciberseguridad e Inteligencia Artificial' ? (
            <>
              <h3>Próximamente: Ciberseguridad e IA</h3>
              <p>Estamos trabajando para incluir los primeros acuerdos de este nuevo grado. ¡Vuelve pronto!</p>
            </>
          ) : (
            <p>No se han encontrado resultados. Prueba con otra búsqueda.</p>
          )}
        </div>
      )}
    </div>
  );
}

export default App;
