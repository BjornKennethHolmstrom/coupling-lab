// Change the name here and it changes everywhere on the site.
export const site = {
	name: 'Institutional Coupling Lab',
	tagline: {
		en: 'An open exploration of freedom, resilience and regenerative societies',
		sv: 'En öppen utforskning av frihet, motståndskraft och regenerativa samhällen'
	},
	question: {
		en: "How might we organise our interdependence so that meeting everyone's needs expands everyone's freedom?",
		sv: 'Hur kan vi organisera vårt ömsesidiga beroende så att allas frihet växer när allas behov möts?'
	},
	repo: 'https://github.com/BjornKennethHolmstrom/coupling-lab', // update after creating the repo
	url: 'https://bjornkennethholmstrom.github.io/coupling-lab' // where the site is published
};

/** Link to a file in the repository, e.g. gh('model/DESIGN_LOG.md') */
export const gh = (path) => `${site.repo}/blob/main/${path}`;
