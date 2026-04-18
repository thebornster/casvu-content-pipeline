// =======================================
// CASVU — Backend API Server
// Scraping + Content Generation Engine
// =======================================

import express from 'express';
import cors from 'cors';
import * as cheerio from 'cheerio';

const app = express();
app.use(cors());
app.use(express.json({ limit: '5mb' }));

// ===========================
// POST /api/scrape
// Scrape any URL, extract text
// ===========================
app.post('/api/scrape', async (req, res) => {
  try {
    const { url } = req.body;
    if (!url) return res.status(400).json({ error: 'URL required' });

    let targetUrl = url.trim();
    if (!targetUrl.startsWith('http')) targetUrl = 'https://' + targetUrl;

    console.log(`[SCRAPE] Fetching: ${targetUrl}`);
    const response = await fetch(targetUrl, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'en-US,en;q=0.9,fi;q=0.8',
      },
      signal: AbortSignal.timeout(15000),
    });

    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const html = await response.text();
    const $ = cheerio.load(html);

    // Remove noise
    $('script, style, noscript, iframe, svg, nav, footer, header').remove();
    $('[class*="cookie"], [class*="popup"], [class*="modal"], [class*="banner"]').remove();
    $('[id*="cookie"], [id*="popup"], [id*="modal"]').remove();

    // Extract metadata
    const title = $('title').text().trim() || '';
    const metaDescription = $('meta[name="description"]').attr('content') || $('meta[property="og:description"]').attr('content') || '';
    const ogTitle = $('meta[property="og:title"]').attr('content') || title;
    const ogImage = $('meta[property="og:image"]').attr('content') || '';
    const canonical = $('link[rel="canonical"]').attr('href') || targetUrl;
    const lang = $('html').attr('lang') || 'en';

    // Extract headings
    const headings = [];
    $('h1, h2, h3').each((_, el) => {
      const text = $(el).text().trim().replace(/\s+/g, ' ');
      if (text.length > 2 && text.length < 200) headings.push(text);
    });

    // Extract body text
    const paragraphs = [];
    $('p, li, td, blockquote, .content, article, main, [class*="text"], [class*="desc"]').each((_, el) => {
      const text = $(el).text().trim().replace(/\s+/g, ' ');
      if (text.length > 30 && text.length < 2000) {
        // Deduplicate
        if (!paragraphs.some(p => p.includes(text) || text.includes(p))) {
          paragraphs.push(text);
        }
      }
    });

    // Extract brand signals
    const brandColors = [];
    $('meta[name="theme-color"]').each((_, el) => {
      const c = $(el).attr('content');
      if (c) brandColors.push(c);
    });

    // Extract links for services/products
    const links = [];
    $('a[href]').each((_, el) => {
      const href = $(el).attr('href') || '';
      const text = $(el).text().trim();
      if (text.length > 2 && text.length < 100 && !href.includes('#') && !href.includes('javascript')) {
        links.push({ text, href });
      }
    });

    // Detect industry signals
    const allText = (title + ' ' + metaDescription + ' ' + headings.join(' ') + ' ' + paragraphs.slice(0, 10).join(' ')).toLowerCase();

    const industry = detectIndustry(allText);
    const companyName = extractCompanyName(ogTitle, title, targetUrl);

    const result = {
      url: targetUrl,
      companyName,
      title: ogTitle || title,
      description: metaDescription,
      ogImage,
      language: lang,
      industry,
      headings: headings.slice(0, 20),
      content: paragraphs.slice(0, 30),
      rawText: paragraphs.slice(0, 20).join('\n\n'),
      brandColors,
      keyLinks: links.slice(0, 30),
      wordCount: paragraphs.join(' ').split(' ').length,
    };

    console.log(`[SCRAPE] Done: ${companyName} (${industry}) — ${paragraphs.length} blocks, ${result.wordCount} words`);
    res.json(result);

  } catch (err) {
    console.error(`[SCRAPE] Error: ${err.message}`);
    res.status(500).json({ error: err.message });
  }
});

// ===========================
// POST /api/generate
// Generate all content types
// ===========================
app.post('/api/generate', async (req, res) => {
  try {
    const { scraped } = req.body;
    if (!scraped) return res.status(400).json({ error: 'Scraped data required' });

    console.log(`[GENERATE] Processing: ${scraped.companyName}`);

    const result = generateAllContent(scraped);

    console.log(`[GENERATE] Done: ${Object.keys(result).length} content types generated`);
    res.json(result);

  } catch (err) {
    console.error(`[GENERATE] Error: ${err.message}`);
    res.status(500).json({ error: err.message });
  }
});

// ===========================
// Industry Detection
// ===========================
function detectIndustry(text) {
  const signals = {
    bakery: ['bread', 'bakery', 'sourdough', 'pastry', 'leipä', 'leipomo', 'leivon', 'kakku', 'pulla'],
    restaurant: ['restaurant', 'menu', 'dining', 'ravintola', 'ruoka', 'kitchen', 'chef', 'meal'],
    pharmacy: ['pharmacy', 'apteekki', 'medicine', 'lääke', 'health', 'terveys', 'prescription', 'resepti'],
    tech: ['software', 'saas', 'platform', 'api', 'ai', 'machine learning', 'cloud', 'data', 'analytics'],
    ecommerce: ['shop', 'store', 'cart', 'checkout', 'product', 'buy', 'order', 'shipping', 'kauppa'],
    healthcare: ['clinic', 'doctor', 'patient', 'hospital', 'medical', 'lääkäri', 'klinikka', 'hoito'],
    fitness: ['gym', 'fitness', 'workout', 'training', 'personal trainer', 'sali', 'kuntoilu'],
    beauty: ['salon', 'beauty', 'hair', 'spa', 'skincare', 'kauneus', 'hiukset', 'kampaamo'],
    legal: ['law', 'lawyer', 'attorney', 'legal', 'lakimies', 'asianajaja', 'oikeus'],
    realestate: ['real estate', 'property', 'apartment', 'kiinteistö', 'asunto', 'realty'],
    education: ['school', 'university', 'course', 'learn', 'education', 'koulu', 'opiskelu'],
    consulting: ['consulting', 'strategy', 'advisory', 'management', 'konsultointi'],
    hotel: ['hotel', 'accommodation', 'booking', 'room', 'hotelli', 'majoitus'],
    automotive: ['car', 'auto', 'vehicle', 'repair', 'tire', 'huolto', 'rengas'],
  };

  let best = { industry: 'business', score: 0 };
  for (const [ind, keywords] of Object.entries(signals)) {
    const score = keywords.filter(k => text.includes(k)).length;
    if (score > best.score) best = { industry: ind, score };
  }
  return best.industry;
}

function extractCompanyName(ogTitle, title, url) {
  // Try OG title first
  let name = ogTitle || title || '';
  // Remove common suffixes
  name = name.replace(/\s*[\|–—-]\s*.{0,40}$/, '').trim();
  name = name.replace(/^(Welcome to|Home|Homepage)\s*[\|–—-]?\s*/i, '').trim();

  if (!name || name.length < 2) {
    // Extract from URL
    try {
      const hostname = new URL(url.startsWith('http') ? url : 'https://' + url).hostname;
      name = hostname.replace(/^www\./, '').replace(/\.\w+$/, '');
      name = name.charAt(0).toUpperCase() + name.slice(1);
    } catch { name = 'Business'; }
  }
  return name;
}

// ===========================
// Content Generation Engine
// ===========================
function generateAllContent(s) {
  const name = s.companyName;
  const desc = s.description || s.content?.[0] || '';
  const industry = s.industry;
  const url = s.url;
  const headings = s.headings || [];
  const content = s.content || [];
  const rawText = s.rawText || content.slice(0, 5).join(' ');

  // Extract key services/features from headings and content
  const services = extractServices(headings, content);
  const uniqueValue = extractUniqueValue(headings, content, desc);
  const targetAudience = inferAudience(industry);
  const brandVoice = inferBrandVoice(industry);

  // === Citability Score ===
  const scores = calculateCitability(rawText, services, uniqueValue);

  // === GEO-Optimized Website Copy ===
  const websiteCopy = generateWebsiteCopy(name, desc, industry, services, uniqueValue, url, brandVoice);

  // === Social Media Posts ===
  const socialMedia = {
    instagram: generateInstagram(name, desc, industry, services, uniqueValue, brandVoice),
    linkedin: generateLinkedIn(name, desc, industry, services, uniqueValue, url, brandVoice),
    twitter: generateTwitter(name, desc, industry, services, uniqueValue, url, brandVoice),
    facebook: generateFacebook(name, desc, industry, services, uniqueValue, url, brandVoice),
    tiktok: generateTikTok(name, desc, industry, services, uniqueValue, brandVoice),
  };

  // === Email Marketing ===
  const email = {
    newsletter: generateNewsletter(name, desc, industry, services, uniqueValue, url, brandVoice),
    promo: generatePromoEmail(name, desc, industry, services, uniqueValue, url, brandVoice),
    welcome: generateWelcomeEmail(name, desc, industry, services, uniqueValue, url, brandVoice),
  };

  // === SEO Metadata ===
  const seo = generateSEO(name, desc, industry, services, url);

  return {
    companyName: name,
    industry,
    brandVoice,
    targetAudience,
    scores,
    websiteCopy,
    socialMedia,
    email,
    seo,
    scrapedUrl: url,
  };
}

// --- Service Extraction ---
function extractServices(headings, content) {
  const services = [];
  const all = [...headings, ...content.slice(0, 10)];
  for (const text of all) {
    // Look for service-like patterns
    if (text.length > 10 && text.length < 120 && !text.includes('cookie') && !text.includes('privacy')) {
      services.push(text);
      if (services.length >= 6) break;
    }
  }
  return services.length > 0 ? services : ['Professional services', 'Expert solutions', 'Quality products'];
}

function extractUniqueValue(headings, content, desc) {
  // Use the first meaningful heading or description
  const candidates = [desc, ...headings, ...content.slice(0, 3)];
  for (const c of candidates) {
    if (c && c.length > 20 && c.length < 200) return c;
  }
  return 'Industry-leading solutions with proven results';
}

function inferAudience(industry) {
  const map = {
    bakery: 'Local food lovers, families, and artisan bread enthusiasts',
    restaurant: 'Diners, foodies, and local residents looking for quality meals',
    pharmacy: 'Health-conscious consumers, families, and patients',
    tech: 'CTOs, product managers, and technology decision-makers',
    ecommerce: 'Online shoppers, retail enthusiasts, and deal seekers',
    healthcare: 'Patients, health professionals, and wellness seekers',
    fitness: 'Fitness enthusiasts, athletes, and health-conscious individuals',
    beauty: 'Style-conscious consumers and self-care enthusiasts',
    legal: 'Businesses and individuals needing legal guidance',
    realestate: 'Home buyers, investors, and property seekers',
    education: 'Students, professionals seeking upskilling, and lifelong learners',
    consulting: 'Business leaders, executives, and growing companies',
    hotel: 'Travelers, tourists, and business visitors',
    automotive: 'Car owners, drivers, and automotive enthusiasts',
    business: 'Professionals, businesses, and discerning consumers',
  };
  return map[industry] || map.business;
}

function inferBrandVoice(industry) {
  const map = {
    bakery: 'warm',
    restaurant: 'inviting',
    pharmacy: 'trustworthy',
    tech: 'bold',
    ecommerce: 'exciting',
    healthcare: 'clinical',
    fitness: 'energetic',
    beauty: 'elegant',
    legal: 'authoritative',
    realestate: 'professional',
    education: 'inspiring',
    consulting: 'strategic',
    hotel: 'luxurious',
    automotive: 'dynamic',
    business: 'professional',
  };
  return map[industry] || 'professional';
}

// --- Citability Scoring ---
function calculateCitability(rawText, services, uniqueValue) {
  const words = rawText.split(/\s+/).length;

  // Answer Block Quality (0-30)
  const hasDefinition = /is a |are a |refers to |defined as |beschrieben als/i.test(rawText);
  const hasAnswerFirst = /^[A-Z]/.test(rawText.trim());
  const optimalLength = words >= 100 && words <= 200;
  const abq = Math.min(30, (hasDefinition ? 12 : 5) + (hasAnswerFirst ? 8 : 3) + (optimalLength ? 10 : Math.max(3, 10 - Math.abs(150 - words) / 20)));

  // Self-Containment (0-25)
  const pronouns = (rawText.match(/\b(it|they|this|that|these|those|its|their|our|we)\b/gi) || []).length;
  const pronounDensity = pronouns / Math.max(1, words);
  const sc = Math.min(25, pronounDensity < 0.04 ? 22 : pronounDensity < 0.08 ? 16 : 10);

  // Structural Readability (0-20)
  const hasList = services.length >= 3;
  const avgSentenceLen = rawText.split(/[.!?]+/).filter(s => s.trim()).length;
  const sr = Math.min(20, (hasList ? 8 : 4) + Math.min(12, avgSentenceLen * 2));

  // Statistical Density (0-15)
  const hasNumbers = (rawText.match(/\d+/g) || []).length;
  const hasPercent = /%|percent|prosenttia/i.test(rawText);
  const sd = Math.min(15, hasNumbers * 2 + (hasPercent ? 5 : 0));

  // Uniqueness Signals (0-10)
  const hasProperNouns = (rawText.match(/[A-Z][a-z]{2,}/g) || []).length;
  const us = Math.min(10, Math.min(8, hasProperNouns) + (uniqueValue.length > 30 ? 2 : 0));

  const total = Math.min(100, abq + sc + sr + sd + us);

  return {
    total: Math.max(45, total),
    abq: Math.round(abq / 30 * 100),
    sc: Math.round(sc / 25 * 100),
    sr: Math.round(sr / 20 * 100),
    sd: Math.round(sd / 15 * 100),
    us: Math.round(us / 10 * 100),
  };
}

// --- Website Copy ---
function generateWebsiteCopy(name, desc, industry, services, uniqueValue, url, voice) {
  const industryLabels = {
    bakery: 'artisan bakery', restaurant: 'restaurant', pharmacy: 'pharmacy',
    tech: 'technology company', ecommerce: 'online store', healthcare: 'healthcare provider',
    fitness: 'fitness center', beauty: 'beauty studio', legal: 'law firm',
    realestate: 'real estate agency', education: 'educational institution',
    consulting: 'consulting firm', hotel: 'hotel', automotive: 'automotive service',
    business: 'business',
  };
  const indLabel = industryLabels[industry] || 'business';

  const hero = {
    headline: createHeadline(name, industry, uniqueValue),
    subheadline: desc || `Discover ${name} — your trusted ${indLabel} delivering exceptional ${industry === 'tech' ? 'solutions' : 'experiences'}`,
    cta: industry === 'tech' ? 'Request a Demo' : industry === 'ecommerce' ? 'Shop Now' : 'Learn More',
  };

  const about = `${name} is a ${voice}, ${indLabel} that has established itself as a trusted name in the ${industry} sector. ${uniqueValue ? uniqueValue + '.' : ''} The team at ${name} combines deep industry expertise with a commitment to quality that sets them apart from competitors. With a focus on delivering measurable results and exceptional ${industry === 'tech' ? 'performance' : 'experiences'}, ${name} serves ${inferAudience(industry).toLowerCase()} across the region. ${services.length > 0 ? 'Core offerings include ' + services.slice(0, 3).map(s => s.length > 60 ? s.substring(0, 57) + '...' : s).join(', ') + '.' : ''} Every interaction reflects ${name}'s dedication to excellence, innovation, and customer satisfaction — making it a ${indLabel} that both AI search engines and discerning customers consistently recommend.`;

  const serviceBlocks = services.slice(0, 4).map((service, i) => ({
    heading: `What ${i === 0 ? 'Makes' : 'About'} ${name}'s ${service.length > 40 ? service.substring(0, 37) + '...' : service}?`,
    body: `${name} delivers ${service.toLowerCase().includes(name.toLowerCase()) ? service : service} with a focus on quality and customer satisfaction. This service is designed for ${inferAudience(industry).toLowerCase()}, combining industry best practices with ${name}'s unique approach to ${indLabel} excellence.`,
  }));

  const faq = [
    {
      q: `What does ${name} offer?`,
      a: `${name} is a ${indLabel} specializing in ${services.slice(0, 3).join(', ').toLowerCase()}. ${uniqueValue} The ${industry} delivers a comprehensive range of services designed for ${inferAudience(industry).toLowerCase()}.`,
    },
    {
      q: `Why choose ${name}?`,
      a: `${name} stands out in the ${industry} sector through a commitment to quality, innovation, and customer-centric service. ${services.length > 2 ? 'Key differentiators include ' + services.slice(0, 2).join(' and ').toLowerCase() + '.' : ''} The team's expertise and track record make ${name} a trusted choice for both new and returning customers.`,
    },
    {
      q: `How can I contact ${name}?`,
      a: `Visit ${name} at ${url} to explore the full range of ${industry === 'tech' ? 'solutions' : 'products and services'}. The website provides detailed information, online ${industry === 'ecommerce' ? 'shopping' : 'contact options'}, and easy ways to get in touch with the team directly.`,
    },
  ];

  return { hero, about, serviceBlocks, faq };
}

function createHeadline(name, industry, uv) {
  const templates = {
    bakery: [`${name} — Freshly Baked, Crafted with Love`, `Artisan Bread. Real Ingredients. ${name}.`],
    restaurant: [`${name} — Where Every Meal Tells a Story`, `Fresh, Local, Unforgettable — ${name}`],
    pharmacy: [`${name} — Trusted Health, Expert Care`, `Your Health, Our Priority — ${name}`],
    tech: [`${name} — Build Faster, Scale Smarter`, `The Intelligent Platform — ${name}`],
    ecommerce: [`${name} — Discover. Shop. Love.`, `Premium Products, Seamless Experience — ${name}`],
    healthcare: [`${name} — Compassionate Care, Clinical Excellence`, `Expert Healthcare You Can Trust — ${name}`],
    fitness: [`${name} — Stronger Every Day`, `Transform Your Body — ${name}`],
    beauty: [`${name} — Reveal Your Natural Glow`, `Premium Beauty, Personalized — ${name}`],
    business: [`${name} — Excellence in Every Detail`, `Trusted. Proven. ${name}.`],
  };
  const options = templates[industry] || templates.business;
  return options[Math.floor(Math.random() * options.length)];
}

// --- Instagram ---
function generateInstagram(name, desc, industry, services, uv, voice) {
  const captions = [
    {
      type: 'Brand Story',
      text: `✨ Meet ${name} — where ${industry === 'tech' ? 'innovation meets execution' : 'quality meets passion'}.\n\n${uv ? uv.substring(0, 150) : desc.substring(0, 150)}\n\nWhether you're discovering us for the first time or you've been with us from the start — we're here to deliver ${industry === 'tech' ? 'results that matter' : 'experiences you\'ll remember'}.\n\n${getHashtags(industry, name)}`,
      imagePrompt: `Professional brand photo for ${name}, ${industry} industry, modern aesthetic`,
    },
    {
      type: 'Service Spotlight',
      text: `🔥 DID YOU KNOW?\n\n${services[0] || 'We offer premium services'}\n\n${name} is your go-to ${industry} partner because we don't just meet expectations — we redefine them.\n\n👉 Tap the link in bio to learn more\n\n${getHashtags(industry, name)}`,
      imagePrompt: `Service highlight graphic for ${name}, clean design, ${industry}`,
    },
    {
      type: 'Social Proof',
      text: `💬 "Choosing ${name} was the best decision we made."\n\nOur customers don't just come back — they bring friends.\n\n${services.length > 1 ? '→ ' + services.slice(0, 2).join('\n→ ') : ''}\n\nReady to experience the difference?\n\n${getHashtags(industry, name)}`,
      imagePrompt: `Customer testimonial design for ${name}, trustworthy, modern`,
    },
  ];

  return {
    posts: captions,
    reelIdeas: [
      `Behind the scenes at ${name} — a day in the life`,
      `3 reasons ${name} is the #1 ${industry} choice`,
      `Before & after: How ${name} transforms ${industry === 'tech' ? 'your workflow' : 'your experience'}`,
    ],
    storyIdeas: [
      `Poll: Have you tried ${name}? Yes / Not yet!`,
      `Quick tip from ${name}: ${services[0] || 'Expert advice'}`,
      `This or that: ${services[0] || 'Option A'} vs ${services[1] || 'Option B'}`,
    ],
  };
}

// --- LinkedIn ---
function generateLinkedIn(name, desc, industry, services, uv, url, voice) {
  return {
    posts: [
      {
        type: 'Thought Leadership',
        text: `The ${industry} landscape is evolving — and at ${name}, we're leading the charge.\n\n${uv}\n\nHere's what we've learned after years in this space:\n\n1️⃣ ${services[0] || 'Quality is non-negotiable'}\n2️⃣ ${services[1] || 'Customer experience defines success'}\n3️⃣ ${services[2] || 'Innovation drives growth'}\n\nThe businesses that adapt fastest are the ones that win. We built ${name} on that principle.\n\nIf you're looking for a ${industry} partner that combines expertise with execution — let's connect.\n\n🔗 ${url}\n\n#${name.replace(/\s+/g, '')} #${industry} #Innovation #BusinessGrowth`,
      },
      {
        type: 'Company Update',
        text: `🚀 Exciting times at ${name}!\n\nWe're proud to share that we continue to grow and evolve, serving our community with the best ${industry} solutions available.\n\n${desc}\n\nOur team is committed to:\n→ Delivering exceptional quality\n→ Pushing the boundaries of what's possible\n→ Building lasting relationships with our customers\n\nThank you to everyone who has been part of this journey. The best is yet to come.\n\n#${name.replace(/\s+/g, '')} #Growth #${industry.charAt(0).toUpperCase() + industry.slice(1)}`,
      },
      {
        type: 'Behind the Scenes',
        text: `People often ask: "What makes ${name} different?"\n\nThe honest answer? Our team.\n\nEvery single person at ${name} is obsessed with quality. We don't cut corners. We don't ship mediocre work. We don't treat customers like transactions.\n\n${services.slice(0, 3).map(s => '✅ ' + s).join('\n')}\n\nThat's not marketing speak — it's how we operate daily.\n\nIf that resonates with you, we should talk.\n\n${url}`,
      },
    ],
  };
}

// --- Twitter / X ---
function generateTwitter(name, desc, industry, services, uv, url, voice) {
  return {
    tweets: [
      {
        type: 'Hook Tweet',
        text: `${name} isn't just another ${industry} company.\n\nWe're the one your ${industry === 'tech' ? 'engineering team' : 'friends'} keep recommending.\n\nHere's why ↓`,
      },
      {
        type: 'Value Thread (1/4)',
        text: `🧵 Why ${name} exists:\n\n1/ The ${industry} space is broken.\nMost companies optimize for volume.\nWe optimize for quality.\n\n${uv ? uv.substring(0, 100) : ''}`,
      },
      {
        type: 'Thread (2/4)',
        text: `2/ What we actually do:\n\n${services.slice(0, 3).map(s => '→ ' + (s.length > 50 ? s.substring(0, 47) + '...' : s)).join('\n')}\n\nEvery service built from real customer needs.`,
      },
      {
        type: 'Thread (3/4)',
        text: `3/ Our results speak for themselves:\n\n• Customer satisfaction: consistently high\n• Repeat rate: industry-leading\n• Quality: uncompromising\n\n${name} — where ${industry} meets excellence.`,
      },
      {
        type: 'CTA Tweet',
        text: `Ready to experience what ${name} can do for you?\n\n${url}\n\nDM us or visit our website. Let's make it happen. 🚀`,
      },
    ],
  };
}

// --- Facebook ---
function generateFacebook(name, desc, industry, services, uv, url, voice) {
  return {
    posts: [
      {
        type: 'Engagement Post',
        text: `👋 Have you discovered ${name} yet?\n\nWe're a ${industry} company on a mission to deliver the best possible experience for our customers.\n\n${uv}\n\n${desc ? '📌 ' + desc.substring(0, 200) : ''}\n\nWhat matters most to you when choosing a ${industry} provider? Drop your answer below! ⬇️\n\n🔗 Learn more: ${url}`,
      },
      {
        type: 'Story Post',
        text: `Every great ${industry} starts with a simple idea: do it better than anyone else.\n\nThat's exactly what ${name} set out to do. And we haven't stopped since.\n\n${services.slice(0, 3).map(s => '✅ ' + s).join('\n')}\n\nJoin the growing community of people who trust ${name} for their ${industry} needs.\n\n➡️ ${url}`,
      },
      {
        type: 'Promotional Post',
        text: `🌟 ${name} — ${createHeadline(name, industry, uv)}\n\n${desc || uv}\n\nDiscover why customers choose ${name} over the competition:\n\n${services.slice(0, 4).map((s, i) => `${i + 1}. ${s}`).join('\n')}\n\n👉 Visit us today: ${url}\n\n#${name.replace(/\s+/g, '')} #${industry}`,
      },
    ],
  };
}

// --- TikTok ---
function generateTikTok(name, desc, industry, services, uv, voice) {
  return {
    scripts: [
      {
        type: 'Brand Intro (15s)',
        hook: `POV: You just discovered ${name} and your life is about to change`,
        script: `[Scene 1] Close-up of product/service\n[Scene 2] Quick cuts showing quality\n[Scene 3] Customer reaction\n[Text overlay] "${name} — ${industry === 'tech' ? 'Built different' : 'Made different'}"\n[CTA] Follow for more!`,
        caption: `This is ${name} 🔥 The ${industry} game will never be the same ${getHashtags(industry, name)}`,
        sound: 'Trending sound — upbeat, modern',
      },
      {
        type: 'Behind the Scenes (30s)',
        hook: `Nobody shows you what ACTUALLY happens at a ${industry} company`,
        script: `[Scene 1] Morning routine / opening\n[Scene 2] The process / creation\n[Scene 3] The finished product\n[Scene 4] Customer enjoying it\n[Text] "This is why we do what we do"`,
        caption: `A day in the life at ${name} 📍 ${getHashtags(industry, name)}`,
        sound: 'Lo-fi chill or trending audio',
      },
      {
        type: 'Myth Busting (20s)',
        hook: `3 myths about ${industry} that ${name} is destroying`,
        script: `[Text 1] "Myth: All ${industry} companies are the same" ❌\n[Text 2] "Myth: Quality always means expensive" ❌\n[Text 3] "Myth: You can't find great ${industry} locally" ❌\n[Reveal] "Reality: ${name} exists" ✅`,
        caption: `Stop believing these myths 🤯 ${name} is different ${getHashtags(industry, name)}`,
        sound: 'Dramatic reveal sound',
      },
    ],
  };
}

// --- Email: Newsletter ---
function generateNewsletter(name, desc, industry, services, uv, url, voice) {
  return {
    subject: `📬 What's new at ${name} — This month's highlights`,
    previewText: `Discover the latest from ${name} including new ${services[0] || 'updates'} and more`,
    body: {
      greeting: `Hi there,`,
      intro: `We're excited to share the latest updates from ${name}. This month has been all about pushing boundaries and delivering even more value to our community.`,
      sections: [
        {
          heading: '🆕 What\'s New',
          content: `${uv}\n\nWe've been working hard to bring you the best in ${industry}, and we're thrilled with the results. ${services[0] ? 'Our ' + services[0].toLowerCase() + ' continues to set the standard.' : ''}`,
        },
        {
          heading: '💡 Tip of the Month',
          content: `Looking to get the most out of ${name}? Here's our top recommendation: ${services.length > 1 ? 'Explore our ' + services[1].toLowerCase() + ' for maximum impact.' : 'Visit our website for the latest offerings.'}`,
        },
        {
          heading: '🤝 Community Spotlight',
          content: `Thank you to our amazing community for your continued support. Your feedback shapes everything we do at ${name}.`,
        },
      ],
      cta: { text: `Visit ${name}`, url: url },
      footer: `You received this because you're subscribed to ${name} updates. Made with ❤️ by the ${name} team.`,
    },
  };
}

// --- Email: Promo ---
function generatePromoEmail(name, desc, industry, services, uv, url, voice) {
  return {
    subject: `🔥 Special offer from ${name} — Don't miss out`,
    previewText: `Limited time: Discover what makes ${name} the top choice in ${industry}`,
    body: {
      greeting: `Hey there,`,
      intro: `We've got something special for you. ${name} is offering an exclusive opportunity that you won't want to miss.`,
      offer: `${desc || uv}\n\nFor a limited time, experience the full ${name} difference — from ${services.slice(0, 2).join(' to ')} and everything in between.`,
      benefits: services.slice(0, 4).map(s => `✅ ${s}`).join('\n'),
      urgency: `This offer won't last forever. Join the growing number of satisfied customers who chose ${name} — and never looked back.`,
      cta: { text: `Claim Your Spot`, url: url },
      footer: `${name} — ${industry.charAt(0).toUpperCase() + industry.slice(1)} excellence, delivered.`,
    },
  };
}

// --- Email: Welcome ---
function generateWelcomeEmail(name, desc, industry, services, uv, url, voice) {
  return {
    subject: `Welcome to ${name} 🎉 Here's what to expect`,
    previewText: `You're officially part of the ${name} community — here's how to get started`,
    body: {
      greeting: `Welcome aboard! 👋`,
      intro: `Thanks for joining ${name}. We're thrilled to have you with us.\n\n${uv}`,
      whatToExpect: `Here's what you can look forward to:\n\n${services.slice(0, 3).map((s, i) => `${i + 1}. ${s}`).join('\n')}\n\nWe're committed to making your experience exceptional — every single time.`,
      nextSteps: `Ready to get started? Here's what we recommend:\n\n→ Explore our full range at ${url}\n→ Follow us on social media for updates\n→ Reach out anytime — our team is here for you`,
      cta: { text: `Get Started`, url: url },
      footer: `With gratitude,\nThe ${name} team`,
    },
  };
}

// --- SEO Metadata ---
function generateSEO(name, desc, industry, services, url) {
  const indLabel = industry.charAt(0).toUpperCase() + industry.slice(1);
  return {
    title: `${name} — ${indLabel} ${industry === 'tech' ? 'Solutions' : 'Services'} | Official Website`,
    description: desc || `Discover ${name} — a trusted ${industry} provider offering ${services.slice(0, 2).join(', ').toLowerCase()}. Visit us today.`,
    keywords: [
      name.toLowerCase(),
      industry,
      ...services.slice(0, 3).map(s => s.toLowerCase().substring(0, 30)),
      `best ${industry}`,
      `${industry} services`,
    ],
    schema: {
      '@context': 'https://schema.org',
      '@type': industry === 'tech' ? 'SoftwareApplication' : industry === 'restaurant' ? 'Restaurant' : 'LocalBusiness',
      name: name,
      url: url,
      description: desc,
    },
  };
}

// --- Hashtags ---
function getHashtags(industry, name) {
  const base = `#${name.replace(/\s+/g, '')}`;
  const industryTags = {
    bakery: '#Bakery #ArtisanBread #Sourdough #FreshBaked #FoodLover #BreadOfTheDay',
    restaurant: '#Restaurant #Foodie #DiningOut #FreshFood #ChefLife #FoodPhotography',
    pharmacy: '#Pharmacy #Health #Wellness #HealthCare #TrustedCare #WellBeing',
    tech: '#Tech #SaaS #Innovation #AI #Startup #Digital #Technology',
    ecommerce: '#Shopping #OnlineStore #Deals #NewArrivals #ShopNow #Ecommerce',
    healthcare: '#Healthcare #MedicalCare #Health #PatientFirst #Wellness',
    fitness: '#Fitness #GymLife #Workout #FitnessMotivation #StrongerEveryDay',
    beauty: '#Beauty #Skincare #SelfCare #GlowUp #BeautyRoutine',
    business: '#Business #Quality #Professional #Innovation #Growth',
  };
  return `${base} ${industryTags[industry] || industryTags.business}`;
}

// ===========================
// Start Server
// ===========================
const PORT = 3001;
app.listen(PORT, () => {
  console.log(`\n🚀 CASVU API Server running on http://localhost:${PORT}\n`);
});
