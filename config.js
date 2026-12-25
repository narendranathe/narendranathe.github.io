// ============================================
// PORTFOLIO CONFIGURATION - NARENDRANATH EDARA
// ============================================

const CONFIG = {

    name: 'Narendranath Edara',

    // ── Availability Badge ─────────────────────────────────────────
    status: {
        available: true,
        tagline: 'Data Engineer · Payroll-Critical Data Platforms · Dallas TX',
        details: [
            { label: 'Work', value: 'Data platforms and reliability' },
            { label: 'Focus',    value: 'Data Engineer · Data Platform Engineer' },
            { label: 'Location', value: 'Dallas, Texas' }
        ]
    },

    // ── Hero Terminal Animation ────────────────────────────────────
    terminal: [
        { type: 'cmd',    text: 'az pipelines run --name db-copydown --parameters env=staging' },
        { type: 'output', text: '[OK] restore · security · CDC instance · AAG listener validated' },
        { type: 'cmd',    text: 'python cdc_merge.py --mode incremental' },
        { type: 'output', text: '[OK] incremental merge applied changes by key' },
        { type: 'cmd',    text: 'pytest backend/tests -q' },
        { type: 'warn',   text: 'Run adapter, document, and provider failure checks' },
    ],

    // Legacy debug display. The current site does not load CONFIG.
    // The counts below are test outcomes on invented inputs, separate from work metrics.
    metrics: {
        current_role: 'Data Engineer at ExponentHR',
        grouped_gross_checks: '6/6 synthetic fixtures',
        direct_gross_checks: '4/6 synthetic fixtures',
        settlement_checks: '9/9 expected lab outcomes including holds',
        publication: 'DOI 10.1080/10495142.2025.2525123',
        easter_egg: true
    },

    // ── RSS Feed Sources ───────────────────────────────────────────
    rss: {
        medium: {
            enabled: false,
            username: 'narendranathedara',
            feedUrl: 'https://medium.com/feed/@narendranathedara',
            profileUrl: 'https://medium.com/@narendranathedara'
        },
        devto: {
            enabled: false,
            username: 'narendranathe',
            feedUrl: 'https://dev.to/feed/narendranathe',
            profileUrl: 'https://dev.to/narendranathe'
        },
        substack: {
            enabled: true,
            username: 'narendranathe',
            feedUrl: 'https://narendranathe.substack.com/feed',
            profileUrl: 'https://narendranathe.substack.com'
        }
    },

    // ── Recommendations ────────────────────────────────────────────
    recommendations: [
        {
            text: "Naren is a great talent in the product ownership space. He is a critical thinker and understands how to analyze a problem, and convert that problem into a tangible requirements doc. He also understands how to take a data driven approach to tackle features and initiatives. Most importantly, he is a quick and humble learner that loves researching the areas of the business that are new to him. I highly recommend Naren for any product, business analyst, or data analyst roles.",
            name: "Richard Enright",
            role: "Lead Product Manager at Harness",
            initials: "RE",
            avatar: "",
            linkedin: "https://www.linkedin.com/in/richard-enright-mba/"
        },
        {
            text: "I had the pleasure of working closely with Narendranath for 3+ years and can confidently attest to his outstanding performance and exceptional work ethic. He had keen eye for solving business problems by identifying trends to improve the overall business of the clients and the company as well. Narendranath was always willing to go above and beyond his responsibilities to support the team and the company's overall goals. His positive attitude, professionalism, and strong communication skills made him a pleasure to work with.",
            name: "Snehal Moni",
            role: "Operations and Policy Analyst at Oregon Health Authority",
            initials: "SM",
            avatar: "",
            linkedin: "https://www.linkedin.com/in/snehal-moni/"
        },
        {
            text: "Narendranath has been an efficient source to the team at all times. He expertly trained himself to adapt to the various sectors of the business and was one of the few people who took up every challenge offered to him.",
            name: "Pranav Suresh",
            role: "Business Effectiveness - CIBC",
            initials: "PS",
            avatar: "",
            linkedin: "https://www.linkedin.com/in/pranav-s-47356a58/"
        }
    ],

    // ── Social Links ───────────────────────────────────────────────
    social: {
        linkedin: 'https://linkedin.com/in/narendranathe',
        github:   'https://github.com/narendranathe',
        email:    'edara.narendranath@gmail.com'
    }
};

// Bridge for app.js which expects window.PORTFOLIO_CONFIG
window.PORTFOLIO_CONFIG = {
    navigation: [
        { label: 'Work', href: '#systems' },
        { label: 'Finance', href: '#reconciliation' },
        { label: 'AI & SQL', href: '#modeling' },
        { label: 'Projects', href: '#projects' },
        { label: 'Experience', href: '#experience' },
        { label: 'Contact', href: '#contact' }
    ],
    links: {
        home:     'index.html',
        resume:   '/static/resume.pdf?v=eb590769',
        linkedin: 'https://www.linkedin.com/in/narendranathe/',
        github:   'https://github.com/narendranathe',
        substack: 'https://narendranathe.substack.com',
        email:    'mailto:edara.narendranath@gmail.com'
    },
    identity: {
        name:             CONFIG.name,
        role:             'Data Engineer, Data Platforms',
        footerStatement: 'I design payroll pipelines and lead database releases at ExponentHR.'
    },
    contactLinks: [
        { label: 'Email',    href: 'mailto:edara.narendranath@gmail.com' },
        { label: 'LinkedIn', href: 'https://www.linkedin.com/in/narendranathe/' },
        { label: 'GitHub',   href: 'https://github.com/narendranathe' },
        { label: 'Substack', href: 'https://narendranathe.substack.com' },
        { label: 'Resume',   href: '/static/resume.pdf?v=eb590769' }
    ]
};
