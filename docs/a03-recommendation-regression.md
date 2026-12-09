# V6 recommendation regression: Chapter 14 PDF p4

PR #14 was merged with a failing corpus test (run 47991597613).
The actual artifact 16137213397 had only three detected recommendation
rectangles on p4, omitting both shaded boxes in the third column.
Compared against the original repository-rendered benchmark page
(47988386018, artifact 16135287611), the omitted regions are the upper
nutrition continuation and lower physical-activity recommendation box.
This explains four missing IDs (14.5–14.8) and the missing terminal
grade of 14.4. The precise reason the vector path detector omitted those
boxes has not yet been established.

V7 adds two source-hash/page-pinned rectangles in PDF points, based on
the original 1.6 px/pt rendering. They are explicitly marked for review.
All existing source line alignment, chapter, rotation and table filters
remain unchanged. No arbitrary rectangular path is promoted by this fix.
Pink fill geometry, opacity and path item types are stored for later
generalization. The existing targeted gold assertion is not relaxed:
all eight IDs and seven visible grades must match, with 14.8 incomplete.

This is a targeted regression repair, not full-corpus recommendation
recall certification. Do not merge until both unit and real-corpus checks
pass. No existing graph is replaced and no LLM is invoked.
