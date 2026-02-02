<script lang="ts">
    import { onMount, onDestroy } from 'svelte';
    import type * as L from 'leaflet';

    interface CityConfig {
        dataFile: string;
    }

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

    let { config }: { config: CityConfig } = $props();

    let mapElement: HTMLDivElement;
    let map: L.Map;

    async function loadCityData(): Promise<CityData | null> {
        try {
            const response = await fetch(`/${config.dataFile}`);
            const cityData: CityData = await response.json();
            return cityData;
        } catch (error) {
            console.error('Erreur lors du chargement des données de la ville:', error);
            return null;
        }
    }

    onMount(async () => {
        const leaflet = await import('leaflet');
        
        // Charger les données de la ville
        const cityData = await loadCityData();
        if (!cityData) return;

        // Centrer la carte sur la ville
        map = leaflet.map(mapElement).setView(cityData.center, cityData.zoom);

        leaflet.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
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

        // Ajouter les stations de métro avec couleurs par ligne
        if (cityData.metro.stations) {
            leaflet.geoJSON(cityData.metro.stations, {
                pointToLayer: (feature: any, latlng: L.LatLng) => {
                    const ligne = feature.properties?.ligne?.toUpperCase() || 'A';
                    const color = cityData.line_colors[ligne] || '#ff0000';
                    return leaflet.circleMarker(latlng, {
                        radius: 8,
                        fillColor: color,
                        color: '#000',
                        weight: 2,
                        opacity: 1,
                        fillOpacity: 0.8
                    });
                },
                onEachFeature: (feature: any, layer: L.Layer) => {
                    if (feature.properties && feature.properties.nom) {
                        (layer as any).bindPopup(`
                            <strong>${feature.properties.nom}</strong><br>
                            Ligne: ${feature.properties.ligne.toUpperCase()}
                        `);
                    }
                }
            }).addTo(map);
        }
    });

    onDestroy(async () => {
        if(map) {
            console.log('Unloading Leaflet map.');
            map.remove();
        }
    });
</script>


<div bind:this={mapElement}></div>

<style>
    @import 'leaflet/dist/leaflet.css';
    div {
        position: absolute;
        top: 60px; /* Espace pour le header */
        left: 0;
        right: 0;
        bottom: 0;
        z-index: 0;
    }
</style>