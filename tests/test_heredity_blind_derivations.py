from scripts.heredity_blind_derivations import solve

def test_reverse_complement_uses_only_the_student_strand_and_choices():
 row={'position':28,'question_type':'single_choice','stem':'A single DNA strand is written 5′-CAGTAC-3′. Which is its complementary strand written 5′ to 3′?','choices':['5′-GTCATG-3′','5′-GTACTG-3′','5′-CATGAC-3′','5′-CTGATG-3′']}
 result=solve(row)
 assert result['correct_index']==1 and result['answer']=='5′-GTACTG-3′'
 # A stale or guessed private key cannot influence the calculation.
 row['answer']='5′-CATGAC-3′';row['correct_index']=2
 assert solve(row)==result
 row['stem']='Choose a nucleotide.'
 assert solve(row)is None


def test_fractional_expected_error_count_is_not_rounded_to_a_whole_error():
 row={'position':32,'question_type':'numeric','stem':'A polymerase copies 2,400,000 bases, and the residual error probability after proofreading is 2 errors per 1,000,000 bases. Calculate the expected number.','choices':[]}
 assert solve(row)['numeric_answer']==4.8
 row['stem']='The residual error rate after proofreading is 2 errors per 800,000 newly copied bases. What is the expected number in 2,000,000 copied bases?'
 assert solve(row)['numeric_answer']==5
 row['stem']='A polymerase copies 2,400,000 bases after proofreading. Calculate the expected number.'
 assert solve(row)is None
