'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
import SaveIconImage from '@/components/SaveIconImage'
import {
	Combobox,
	ComboboxContent,
	ComboboxEmpty,
	ComboboxInput,
	ComboboxItem,
	ComboboxList
} from '@/components/ui/combobox'
import type { SaveIconEntry } from '@/lib/save-icons'

/** A game in the picker: what it's found by, and how many icons it has. */
type GameOption = {
	slug: string
	name: string
	ja?: string
	aliases?: string[]
	count: number
}

/** Lowercased and without accents, so "pokemon" finds "Pokémon". */
const fold = (s: string) =>
	s
		.normalize('NFD')
		.replace(/\p{Diacritic}/gu, '')
		.toLowerCase()

/**
 * The /save-icons page: every game's save icons in one grid, and a picker
 * that narrows it to one game (found by its name, Japanese title or other
 * names), kept in the URL as ?game=<game id>.
 */
export default function SaveIconIndex({ icons }: { icons: SaveIconEntry[] }) {
	const [gameSlug, setGameSlug] = useState<string | null>(null)
	const [restored, setRestored] = useState(false)

	useEffect(() => {
		setGameSlug(new URLSearchParams(location.search).get('game'))
		setRestored(true)
	}, [])

	useEffect(() => {
		if (!restored) return
		history.replaceState(
			null,
			'',
			gameSlug
				? `?${new URLSearchParams({ game: gameSlug })}`
				: location.pathname
		)
	}, [gameSlug, restored])

	// Icons come sorted by game, so the games are too.
	const games = useMemo(() => {
		const bySlug = new Map<string, GameOption>()
		for (const { gameSlug, game, ja, aliases, hasVmuIcon } of icons) {
			const option = bySlug.get(gameSlug) ?? {
				slug: gameSlug,
				name: game,
				ja,
				aliases,
				count: 0
			}
			option.count += hasVmuIcon ? 2 : 1
			bySlug.set(gameSlug, option)
		}
		return [...bySlug.values()]
	}, [icons])

	// An unknown ?game= shows everything rather than nothing.
	const selected = games.find(g => g.slug === gameSlug) ?? null
	const results = useMemo(
		() =>
			cards(selected ? icons.filter(i => i.gameSlug === selected.slug) : icons),
		[icons, selected]
	)
	const total = useMemo(() => cards(icons).length, [icons])

	return (
		<div className="flex flex-col gap-6">
			<div className="flex flex-col gap-3">
				<Combobox
					items={games}
					value={selected}
					onValueChange={game => setGameSlug(game?.slug ?? null)}
					itemToStringLabel={game => game.name}
					isItemEqualToValue={(a, b) => a.slug === b.slug}
					filter={(game, query) =>
						[game.name, game.ja, ...(game.aliases ?? [])].some(
							name => name !== undefined && fold(name).includes(fold(query))
						)
					}
				>
					<ComboboxInput
						placeholder="Pick a game…"
						aria-label="Show one game's save icons"
						showClear
					/>
					<ComboboxContent>
						<ComboboxEmpty>No game found.</ComboboxEmpty>
						<ComboboxList>
							{(game: GameOption) => (
								<ComboboxItem key={game.slug} value={game}>
									<span className="truncate">{game.name}</span>
									<span className="text-muted-foreground ml-auto text-xs">
										{game.count}
									</span>
								</ComboboxItem>
							)}
						</ComboboxList>
					</ComboboxContent>
				</Combobox>
				<span
					className="text-muted-foreground text-right text-sm"
					aria-live="polite"
				>
					{selected
						? `${results.length} of ${total} icons`
						: `${total} icons · ${games.length} ${games.length === 1 ? 'game' : 'games'}`}
				</span>
			</div>

			<ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
				{results.map(({ icon, vmu }) => (
					<SaveIconCard
						key={vmu ? `${icon.id}-vmu` : icon.id}
						icon={icon}
						vmu={vmu}
					/>
				))}
			</ul>
		</div>
	)
}

/**
 * One card per image: a memory card icon carries two, its colour icon and the
 * 1-bit one the VMU shows, and gets a card for each, side by side.
 */
const cards = (icons: SaveIconEntry[]) =>
	icons.flatMap(icon => [
		{ icon, vmu: false },
		...(icon.hasVmuIcon ? [{ icon, vmu: true }] : [])
	])

function SaveIconCard({ icon, vmu }: { icon: SaveIconEntry; vmu: boolean }) {
	const game = icon.hasPage ? (
		<Link
			href={`/games/${icon.gameSlug}`}
			className="hover:text-foreground truncate underline-offset-2 hover:underline"
		>
			{icon.game}
		</Link>
	) : (
		<span className="truncate">{icon.game}</span>
	)
	return (
		<li className="border-border bg-card hover:border-foreground flex flex-col border">
			<div className="flex items-center justify-center gap-3 p-4">
				{vmu ? (
					// The 1-bit icon the VMU shows, like the rest of the VMU art.
					<img
						src={`/save-icons/${icon.id}-vmu.png`}
						alt={`${icon.game}: ${icon.title}, on the VMU`}
						width={32}
						height={32}
						loading="lazy"
						className="pixelated aspect-square h-auto w-24 dark:invert"
					/>
				) : (
					<SaveIconImage icon={icon} className="w-24" />
				)}
			</div>
			<div className="border-border flex flex-col gap-0.5 border-t px-3 py-2 text-xs">
				<span className="truncate" title={icon.title}>
					{icon.title}
				</span>
				<span className="text-muted-foreground flex min-w-0">{game}</span>
				<span
					className="text-muted-foreground/70 truncate"
					title={icon.description}
					lang="ja"
				>
					{icon.vmuName}
				</span>
				{icon.kind === 'memory-card' && (
					<span className="text-muted-foreground/70">
						{vmu ? 'VMU screen' : 'Dreamcast menu'}
						{icon.madeByGame === null && (
							<span title="Not yet found on the game's disc: it may be the game's, or made with a tool">
								{' '}
								· unverified
							</span>
						)}
					</span>
				)}
			</div>
		</li>
	)
}
