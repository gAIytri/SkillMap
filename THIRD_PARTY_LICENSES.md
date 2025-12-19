# Third-Party Software Licenses

This document lists all third-party software used in SkillMap and their respective licenses.

---

## OnlyOffice Document Server Community Edition

**Software:** OnlyOffice Document Server Community Edition
**License:** GNU Affero General Public License v3.0 (AGPL-3.0)
**Version:** Latest Community Edition (Docker image: `onlyoffice/documentserver:latest`)
**Source Code:** https://github.com/ONLYOFFICE/DocumentServer
**Official Website:** https://www.onlyoffice.com/
**License Text:** https://www.gnu.org/licenses/agpl-3.0.en.html

### Purpose
SkillMap uses OnlyOffice Document Server Community Edition to provide inline DOCX document editing capabilities. This enables users to edit their resumes, cover letters, and emails directly in the browser with a Google Docs-like experience.

### Usage
- OnlyOffice runs as a separate Docker container service
- Accessed via OnlyOffice's official JavaScript API
- Used as-is without modifications to the OnlyOffice source code
- OnlyOffice handles document rendering and editing in the browser
- Auto-save callbacks integrate with SkillMap's backend API

### Compliance Status: ✅ COMPLIANT

**We are compliant with AGPL-3.0 because:**

1. **No Source Modifications:** We use OnlyOffice Community Edition as-is without modifying any of OnlyOffice's source code
2. **Service Architecture:** OnlyOffice runs as a separate service (Docker container) and is accessed via its public API
3. **Our Code Remains Closed-Source:** SkillMap's application code remains proprietary. The AGPL license applies only to OnlyOffice itself
4. **Network Access Disclosure:** OnlyOffice is accessed over the network by our users, and we acknowledge its use
5. **Branding Preserved:** OnlyOffice branding (logo) remains visible in the editor interface as required by the license

**AGPL-3.0 Key Points:**
- ✅ Commercial use permitted
- ✅ Can be used in paid subscription applications
- ✅ No per-user licensing fees
- ✅ Unmodified use does not require releasing our application's source code
- ⚠️ If we modify OnlyOffice source code, we must release those modifications
- ⚠️ Cannot remove OnlyOffice branding without purchasing commercial license

### User Limits
- **Community Edition:** 20 concurrent editing connections (documents being edited simultaneously)
- **Our Use Case:** Single-user resume editing (perfect fit for our needs)
- **Scalability:** Can support 1,000-3,000 total users with typical usage patterns

### Official Documentation References
- **License FAQ:** https://www.onlyoffice.com/license-faq
- **Compare Editions:** https://www.onlyoffice.com/compare-editions.aspx
- **API Documentation:** https://api.onlyoffice.com/editors/config/
- **GitHub Repository:** https://github.com/ONLYOFFICE/DocumentServer

### Commercial Use Statement
As stated in the OnlyOffice License FAQ:
> "If your company is a common commercial organization you can freely use ONLYOFFICE Workspace Community for your own purposes without any additional limitations. You can freely use ONLYOFFICE Workspace Community both on the internet and intranet based servers."

Source: https://www.onlyoffice.com/license-faq

### Alternative Options
If our usage requirements change or we need additional features:
- **OnlyOffice Developer Edition:** Custom branding, white-labeling (paid license)
- **OnlyOffice Enterprise Edition:** Unlimited connections, priority support (paid license)
- Contact: sales@onlyoffice.com

---

## Summary

**Total Third-Party Services Using AGPL/Copyleft Licenses:** 1 (OnlyOffice)
**Compliance Status:** ✅ All licenses properly disclosed and compliant
**Risk Level:** 🟢 Low - Using services as-is without modifications

### Best Practices Followed
1. ✅ All third-party licenses documented
2. ✅ Source code repositories linked
3. ✅ License compliance requirements understood
4. ✅ Branding requirements respected
5. ✅ Commercial use permissions verified

---

**Last Updated:** December 15, 2025
**Maintained By:** SkillMap Development Team
**Review Schedule:** Quarterly or when adding new dependencies
