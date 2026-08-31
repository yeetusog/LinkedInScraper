"""
Extraction logic: HTML -> structured profile fields.

Design note (read this before adapting to a different source):
Real profile pages rarely expose stable, semantic class names — markup gets
regenerated on every deploy with hashed class names, and the DOM structure
itself shifts over time. To make that adaptation problem visible (rather than
pretend it doesn't exist), every field lookup here tries a short *list* of
selector strategies, in priority order, and falls back down the list. The
three mock profiles in mock_profiles/ deliberately use two different markup
conventions (semantic classes vs. data-field attributes) so this fallback
logic is exercised, not just declared.

If you ever point this at a different real source, you would add that
source's selectors to the top of each list — nothing else about the
extraction pipeline needs to change.
"""
from typing import List, Optional
from bs4 import BeautifulSoup

from app.models import (
    ProfileData,
    ExperienceItem,
    EducationItem,
    CertificationItem,
    LanguageItem,
)


def _first_text(scope, selectors: List[str]) -> Optional[str]:
    """Try each CSS selector in order; return the first non-empty text found."""
    for sel in selectors:
        el = scope.select_one(sel)
        if el:
            text = el.get_text(strip=True)
            if text:
                return text
    return None


def _first_attr(scope, selectors_attrs: List[tuple]) -> Optional[str]:
    """Try each (selector, attribute) pair in order; return the first match."""
    for sel, attr in selectors_attrs:
        el = scope.select_one(sel)
        if el and el.has_attr(attr):
            val = el.get(attr)
            if val:
                return val
    return None


def _all_blocks(soup, selectors: List[str]):
    """Try each selector in order; return the first non-empty set of block elements."""
    for sel in selectors:
        blocks = soup.select(sel)
        if blocks:
            return blocks
    return []


def extract_profile(html: str, source_url: str) -> ProfileData:
    soup = BeautifulSoup(html, "html.parser")
    warnings: List[str] = []

    name = _first_text(soup, [".profile-name", "[data-field='name']", "h1"])
    headline = _first_text(soup, [".profile-headline", "[data-field='headline']"])
    location = _first_text(soup, [".profile-location", "[data-field='location']"])
    about = _first_text(soup, [".about-text", "[data-field='about']", ".profile-about"])
    image = _first_attr(
        soup,
        [
            (".profile-image", "src"),
            ("[data-field='profile-image']", "src"),
        ],
    )

    if not name:
        warnings.append("Could not locate a name field with known selectors.")

    # Experience
    experience: List[ExperienceItem] = []
    exp_blocks = _all_blocks(soup, [".experience-item", "[data-field='experience-entry']"])
    for block in exp_blocks:
        experience.append(
            ExperienceItem(
                title=_first_text(block, [".exp-title", "[data-field='exp-title']"]),
                company=_first_text(block, [".exp-company", "[data-field='exp-company']"]),
                duration=_first_text(block, [".exp-duration", "[data-field='exp-duration']"]),
                description=_first_text(
                    block, [".exp-description", "[data-field='exp-description']"]
                ),
            )
        )
    if not exp_blocks:
        warnings.append("No experience entries found.")

    # Education
    education: List[EducationItem] = []
    edu_blocks = _all_blocks(soup, [".education-item", "[data-field='education-entry']"])
    for block in edu_blocks:
        education.append(
            EducationItem(
                school=_first_text(block, [".edu-school", "[data-field='edu-school']"]),
                degree=_first_text(block, [".edu-degree", "[data-field='edu-degree']"]),
                field=_first_text(block, [".edu-field", "[data-field='edu-field']"]),
                duration=_first_text(block, [".edu-duration", "[data-field='edu-duration']"]),
            )
        )
    if not edu_blocks:
        warnings.append("No education entries found.")

    # Skills (flat list of strings)
    skills: List[str] = []
    skill_els = soup.select(".skill-item") or soup.select("[data-field='skill']")
    for el in skill_els:
        text = el.get_text(strip=True)
        if text:
            skills.append(text)

    # Certifications
    certifications: List[CertificationItem] = []
    cert_blocks = _all_blocks(soup, [".cert-item", "[data-field='cert-entry']"])
    for block in cert_blocks:
        certifications.append(
            CertificationItem(
                name=_first_text(block, [".cert-name", "[data-field='cert-name']"]),
                issuer=_first_text(block, [".cert-issuer", "[data-field='cert-issuer']"]),
                date=_first_text(block, [".cert-date", "[data-field='cert-date']"]),
            )
        )

    # Languages
    languages: List[LanguageItem] = []
    lang_blocks = _all_blocks(soup, [".language-item", "[data-field='language-entry']"])
    for block in lang_blocks:
        languages.append(
            LanguageItem(
                name=_first_text(block, [".lang-name", "[data-field='lang-name']"]),
                proficiency=_first_text(block, [".lang-level", "[data-field='lang-level']"]),
            )
        )

    return ProfileData(
        source_url=source_url,
        name=name,
        headline=headline,
        location=location,
        about=about,
        profile_image_url=image,
        experience=experience,
        education=education,
        skills=skills,
        certifications=certifications,
        languages=languages,
        warnings=warnings,
    )
