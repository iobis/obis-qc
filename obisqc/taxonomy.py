from typing import Dict, List
from obisqc.model import Record, RANKS, RANK_IDS
from obisqc.util.aphia import match_worms, check_annotated_list, fetch, detect_lsid, detect_external
import logging
from obisqc.model import AphiaInfo, Taxon
from obisqc.util.flags import Flag
from obisqc.util.aphia import is_accepted, convert_environment
from obisqc.util.timing import Timings, measure
from typing import Optional


logger = logging.getLogger(__name__)


def check_fields(taxa: Dict[str, AphiaInfo]) -> None:
    """Check if taxonomy related fields are present."""
    logger.debug("Checking taxonomy fields")
    for key, taxon in taxa.items():
        if taxon.get("scientificName") is None:
            taxon.set_missing("scientificName")
        if taxon.get("scientificNameID") is None:
            taxon.set_missing("scientificNameID")


def check_taxa(taxa: Dict[str, AphiaInfo], timings: Optional[Timings] = None) -> None:
    """Run all steps for taxonomic quality control."""

    with measure(timings, "taxonomy: fields and LSIDs"):
        check_fields(taxa)
        detect_lsid(taxa)
    with measure(timings, "taxonomy: external IDs (WoRMS API)"):
        detect_external(taxa)
    match_worms(taxa, timings=timings)
    with measure(timings, "taxonomy: annotated list"):
        check_annotated_list(taxa)
    with measure(timings, "taxonomy: Aphia info fetch"):
        fetch(taxa)


def check(records: List[Record], timings: Optional[Timings] = None) -> None:
    with measure(timings, "taxonomy: grouping"):
        taxa, indexes = group_taxa(records)

    # submit all sets of taxonomic information to the aphia component

    logger.debug("Checking %s taxonomy field sets" % (len(taxa.keys())))
    check_taxa(taxa, timings=timings)

    with measure(timings, "taxonomy: interpretation"):
        interpret_taxa(records, taxa, indexes)


def group_taxa(records: List[Record]):
    """Map all input rows to unique sets of taxonomic information."""

    taxa: Dict[str, Taxon] = {}
    indexes: Dict[str, List[int]] = {}

    for index, record in enumerate(records):
        taxonomy = record.get_taxonomy()
        hash = taxonomy.get_hash()
        if hash in indexes:
            indexes[hash].append(index)
        else:
            taxa[hash] = taxonomy
            indexes[hash] = [index]

    return taxa, indexes


def interpret_taxa(records: List[Record], taxa: Dict[str, Taxon], indexes: Dict[str, List[int]]) -> None:
    """Process Aphia results and merge them back into the records."""

    for hash, taxon in taxa.items():

        if taxon.aphia_info is None:
            taxon.set_flag(Flag.NO_MATCH)
            taxon.dropped = True
            if taxon.get("scientificNameID") is not None:
                taxon.set_invalid("scientificNameID")

        else:

            master_aphia_info = None
            taxon.dropped = False

            if not is_accepted(taxon.aphia_info):
                if taxon.aphia_info_accepted is not None:
                    taxon.set_interpreted("unaccepted", int(taxon.aphia_info["record"]["AphiaID"]))
                    master_aphia_info = taxon.aphia_info_accepted
                else:
                    taxon.set_flag(Flag.NO_ACCEPTED_NAME)
                    taxon.set_interpreted("unaccepted", None)
                    master_aphia_info = taxon.aphia_info
            else:
                taxon.set_interpreted("unaccepted", None)
                master_aphia_info = taxon.aphia_info

            # populate other fields

            taxon.set_interpreted("scientificName", master_aphia_info["record"]["scientificname"])
            taxon.set_interpreted("aphiaid", int(master_aphia_info["record"]["AphiaID"]))
            taxon.set_interpreted("marine", convert_environment(master_aphia_info["record"]["isMarine"]))
            taxon.set_interpreted("brackish", convert_environment(master_aphia_info["record"]["isBrackish"]))
            taxon.set_interpreted("terrestrial", convert_environment(master_aphia_info["record"]["isTerrestrial"]))

            if "hab" in master_aphia_info["record"]:
                taxon.set_interpreted("hab", master_aphia_info["record"]["hab"])
            if "wrims" in master_aphia_info["record"]:
                taxon.set_interpreted("wrims", master_aphia_info["record"]["wrims"])
            if "redlist_category" in master_aphia_info["record"]:
                taxon.set_interpreted("redlist_category", master_aphia_info["record"]["redlist_category"])

            for rank in RANKS:
                if rank in master_aphia_info["record"]:
                    taxon.set_interpreted(rank, master_aphia_info["record"][rank])
            for rank_id in RANK_IDS:
                if rank_id in master_aphia_info["record"]:
                    taxon.set_interpreted(rank_id, master_aphia_info["record"][rank_id])

            # derive marine flag

            if taxon.get_interpreted("marine") is False and taxon.get_interpreted("brackish") is False:
                taxon.set_flag(Flag.NOT_MARINE)
                taxon.dropped = True
            elif taxon.get_interpreted("marine") is not True and taxon.get_interpreted("brackish") is not True:
                taxon.set_flag(Flag.MARINE_UNSURE)

    # merge results back into records

    for hash, taxon in taxa.items():

        for index in indexes[hash]:

            if taxon.dropped:
                records[index].dropped = True
            records[index].flags.extend(taxon.flags)
            records[index].merge_taxonomy(taxon)
