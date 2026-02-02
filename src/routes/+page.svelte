<script lang="ts">
  import "../app.css";

  const cities = [
    {
      id: 'rennes',
      name: 'Rennes',
      description: 'Métro de Rennes - 2 lignes',
      image: '/rennes-preview.jpg' // À ajouter plus tard
    }
    // Autres villes à ajouter plus tard
  ];
</script>

<svelte:head>
  <title>Transport Guessr - Choisissez votre ville</title>
</svelte:head>

<div class="container">
  <header>
    <h1>🚇 Transport Guessr</h1>
    <p>Testez vos connaissances des transports en commun !</p>
  </header>

  <main>
    <h2>Choisissez une ville :</h2>
    <div class="cities-grid">
      {#each cities as city}
        <a href="/{city.id}" class="city-card">
          <div class="city-info">
            <h3>{city.name}</h3>
            <p>{city.description}</p>
          </div>
        </a>
      {/each}
    </div>
  </main>
</div>

<style>
  .container {
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    right: 0 !important;
    bottom: 0 !important;
    height: 100vh !important;
    width: 100vw !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
    align-items: center !important;
    padding: 2rem !important;
    background: #4f46e5 !important;
    color: white !important;
    margin: 0 !important;
    box-sizing: border-box !important;
    max-width: none !important;
  }

  header {
    text-align: center;
    margin-bottom: 3rem;
  }

  h1 {
    font-size: 3rem;
    margin-bottom: 1rem;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
  }

  h2 {
    text-align: center;
    margin-bottom: 2rem;
    font-size: 1.5rem;
  }

  .cities-grid {
    display: grid;
    gap: 1.5rem;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    max-width: 800px;
  }

  .city-card {
    background: rgba(255, 255, 255, 0.1);
    border: 2px solid rgba(255, 255, 255, 0.2);
    border-radius: 12px;
    padding: 2rem;
    text-decoration: none;
    color: inherit;
    transition: all 0.3s ease;
    backdrop-filter: blur(10px);
  }

  .city-card:hover {
    transform: translateY(-5px);
    background: rgba(255, 255, 255, 0.2);
    border-color: rgba(255, 255, 255, 0.4);
    box-shadow: 0 10px 30px rgba(0,0,0,0.2);
  }

  .city-info h3 {
    margin-bottom: 0.5rem;
    font-size: 1.5rem;
  }

  .city-info p {
    opacity: 0.8;
    line-height: 1.4;
  }
</style>
