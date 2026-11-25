<script lang="ts">
	import { resolve } from '$app/paths';
	import RobloxPromo from '#lib/RobloxPromo.svelte';
</script>

<svelte:head>
	<title>Bananini Games: Let it Plow on Roblox</title>
</svelte:head>

<RobloxPromo />

<p class="wrap more">
	<a href={resolve('/builds')}>Minecraft build battles &amp; downloads →</a>
</p>

<style>
	.more {
		margin-top: 40px;
		text-align: center;
	}
	.more a {
		font-size: 16px;
		font-weight: 700;
		color: rgba(255, 255, 255, 0.85);
		text-decoration: underline;
		text-underline-offset: 3px;
	}
	.more a:hover {
		color: #fff;
	}
	.more a:focus-visible {
		outline: 3px solid var(--accent);
		outline-offset: 3px;
	}
</style>
