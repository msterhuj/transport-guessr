<script lang="ts">
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import LeafletMap from '$lib/LeafletMap.svelte';
  
  $: city = $page.params.city;

  const cityConfigs = {
    'rennes': {
      dataFile: 'rennes.geojson'
    }
  };

  $: currentConfig = cityConfigs[city as keyof typeof cityConfigs];

  let cityData: { name: string } | null = null;

  // Charger les données de base de la ville pour affichage
  onMount(async () => {
    if (currentConfig) {
      try {
        const response = await fetch(`/${currentConfig.dataFile}`);
        const data = await response.json();
        cityData = { name: data.name };
      } catch (error) {
        console.error('Erreur lors du chargement des données:', error);
      }
    }
  });

  // Rediriger si la ville n'existe pas
  $: if (!currentConfig && typeof window !== 'undefined') {
    window.location.href = '/';
  }
</script>

<svelte:head>
  <title>Transport Guessr - {cityData?.name || 'Chargement...'}</title>
</svelte:head>

{#if currentConfig}
  <div class="game-container">
    <header class="game-header">
      <a href="/" class="back-button">← Retour</a>
      <h1>{cityData?.name || 'Chargement...'} Metro Guessr</h1>
    </header>
    
    <LeafletMap config={currentConfig} />
  </div>
{:else}
  <div class="error">
    <h1>Ville non trouvée</h1>
    <a href="/">Retour à l'accueil</a>
  </div>
{/if}

<style>
  .game-container {
    position: relative;
    height: 100vh;
    width: 100vw;
  }

  .game-header {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    background: rgba(0, 0, 0, 0.8);
    color: white;
    padding: 1rem;
    display: flex;
    align-items: center;
    gap: 1rem;
    z-index: 1000;
    backdrop-filter: blur(10px);
  }

  .back-button {
    color: white;
    text-decoration: none;
    padding: 0.5rem 1rem;
    border: 1px solid rgba(255, 255, 255, 0.3);
    border-radius: 6px;
    transition: all 0.3s ease;
  }

  .back-button:hover {
    background: rgba(255, 255, 255, 0.1);
    border-color: rgba(255, 255, 255, 0.5);
  }

  .game-header h1 {
    margin: 0;
    font-size: 1.5rem;
  }

  .error {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    height: 100vh;
    background: #ff6b6b;
    color: white;
    text-align: center;
  }

  .error a {
    color: white;
    margin-top: 1rem;
    text-decoration: underline;
  }
</style>