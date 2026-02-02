<script lang="ts">
    import { onMount, onDestroy } from 'svelte';
    import type * as L from 'leaflet';

    interface CityData {
        name: string;
        center: [number, number];
        zoom: number;
        line_colors: Record<string, string>;
        metro: {
            stations: any[];
            lines: any[];
        };
    }

    let { 
        config, 
        cityData, 
        discoveredStations 
    }: { 
        config: { dataFile: string }, 
        cityData: CityData | null,
        discoveredStations: Set<string>
    } = $props();

    let mapElement: HTMLDivElement;
    let map: L.Map;
    let stationLayers: L.Layer[] = [];
    let stationMarkersMap = new Map<string, L.Layer[]>();

    function initializeStationMarkers(data: CityData) {
        if (!map) return;
        
        const leaflet = (window as any).L;
        if (!leaflet) return;
        
        // Clear existing station markers
        stationLayers.forEach(layer => {
            if (map.hasLayer(layer)) {
                map.removeLayer(layer);
            }
        });
        stationMarkersMap.clear();
        stationLayers = [];
        
        // Add station markers with current discovered state
        leaflet.geoJSON(data.metro.stations, {
            pointToLayer: (feature: any, latlng: L.LatLng) => {
                const ligne = feature.properties?.ligne?.toUpperCase() || 'A';
                const color = data.line_colors[ligne] || '#ff0000';
                const stationName = feature.properties.nom;
                const isDiscovered = discoveredStations.has(stationName);
                
                return leaflet.circleMarker(latlng, {
                    radius: isDiscovered ? 8 : 6,
                    fillColor: color,
                    color: isDiscovered ? '#ffff00' : '#000',
                    weight: isDiscovered ? 3 : 1,
                    opacity: isDiscovered ? 1 : 0.3,
                    fillOpacity: isDiscovered ? 1 : 0.3
                });
            },
            onEachFeature: (feature: any, layer: L.Layer) => {
                if (feature.properties && feature.properties.nom) {
                    const stationName = feature.properties.nom;
                    const ligne = feature.properties.ligne.toUpperCase();
                    const isDiscovered = discoveredStations.has(stationName);
                    
                    if (isDiscovered) {
                        (layer as any).bindPopup(`
                            <strong>✓ ${stationName}</strong><br>
                            Ligne: ${ligne}<br>
                            <em>Découverte !</em>
                        `);
                    } else {
                        (layer as any).bindPopup(`
                            <strong>??? Station</strong><br>
                            Ligne: ${ligne}<br>
                            <em>Trouvez le nom pour découvrir !</em>
                        `);
                    }
                    
                    if (!stationMarkersMap.has(stationName)) {
                        stationMarkersMap.set(stationName, []);
                    }
                    stationMarkersMap.get(stationName)?.push(layer);
                    
                    stationLayers.push(layer);
                }
            }
        }).addTo(map);
    }

    function highlightDiscoveredStation(station: any) {
        if (!map) return;
        
        const leaflet = (window as any).L;
        if (!leaflet) return;

        const coords = station.geometry.coordinates;
        const ligne = station.properties?.ligne?.toUpperCase() || 'A';
        const color = cityData?.line_colors[ligne] || '#ff0000';
        
        const highlightMarker = leaflet.circleMarker([coords[1], coords[0]], {
            radius: 12,
            fillColor: color,
            color: '#ffff00',
            weight: 3,
            opacity: 1,
            fillOpacity: 1
        }).addTo(map);
        
        highlightMarker.bindPopup(`
            <strong>✓ ${station.properties.nom}</strong><br>
            Ligne: ${station.properties.ligne.toUpperCase()}<br>
            <em>Découverte !</em>
        `);
    }

    // Méthodes publiques pour l'interaction avec le composant parent
    export function highlightStations(stations: any[]) {
        stations.forEach(station => {
            highlightDiscoveredStation(station);
        });
        
        // Center map on first station instance
        if (stations.length > 0) {
            const coords = stations[0].geometry.coordinates;
            map?.setView([coords[1], coords[0]], Math.max(map.getZoom(), 15));
        }
    }

    export function updateStationDisplay() {
        if (cityData) {
            initializeStationMarkers(cityData);
        }
    }

    onMount(async () => {
        const leaflet = await import('leaflet');
        
        // Store leaflet globally for use in other functions
        (window as any).L = leaflet;
    });

    // Initialiser la carte quand cityData devient disponible
    $effect(() => {
        if (!cityData || map) return;

        const leaflet = (window as any).L;
        if (!leaflet) return;

        // Centrer la carte sur la ville (sans contrôles de zoom)
        map = leaflet.map(mapElement, { 
            zoomControl: false 
        }).setView(cityData.center, cityData.zoom);

        // Utiliser CartoDB Light (style minimal)
        leaflet.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
            maxZoom: 20
        }).addTo(map);

        // Ajouter les lignes de métro avec les couleurs appropriées
        if (cityData.metro.lines) {
            leaflet.geoJSON(cityData.metro.lines, {
                style: (feature) => {
                    const ligne = feature?.properties?.ligne?.toUpperCase() || 'A';
                    const color = cityData.line_colors[ligne] || '#ff7800';
                    return {
                        color: color,
                        weight: 4,
                        opacity: 0.8
                    };
                }
            }).addTo(map);
        }

        // Ajouter les stations de métro avec état initial
        initializeStationMarkers(cityData);
    });

    // Mettre à jour l'affichage quand les stations découvertes changent
    $effect(() => {
        if (cityData && map) {
            initializeStationMarkers(cityData);
        }
    });

    onDestroy(() => {
        if(map) {
            console.log('Unloading Leaflet map.');
            map.remove();
        }
    });
</script>

<div bind:this={mapElement} class="map-container"></div>

<style>
    @import 'leaflet/dist/leaflet.css';

    .map-container {
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        z-index: 0;
    }
</style>